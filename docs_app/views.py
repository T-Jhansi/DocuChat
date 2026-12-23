from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import ChatMessage, Document
from .serializers import AskQuestionSerializer, ChatMessageSerializer, DocumentSerializer
from .services import answer_question, index_document


def workspace(request, doc_id=None):
    documents = Document.objects.all()
    active_doc = None
    if doc_id is not None:
        active_doc = get_object_or_404(Document, id=doc_id)
    elif documents.exists():
        active_doc = documents.first()

    chat_messages = active_doc.messages.all() if active_doc else []
    return render(
        request,
        "index.html",
        {
            "documents": documents,
            "active_doc": active_doc,
            "chat_messages": chat_messages,
        },
    )


@require_POST
def upload_document(request):
    title = request.POST.get("title", "").strip()
    raw_text = request.POST.get("raw_text", "").strip()
    source_file = request.FILES.get("source_file")

    if not title:
        title = source_file.name if source_file else "Untitled Document"

    if source_file or raw_text:
        doc = Document.objects.create(title=title, raw_text=raw_text, source_file=source_file)
        index_document(doc)
        return redirect("workspace_doc", doc_id=doc.id)
    return redirect("workspace")


@require_POST
def ask_web(request, doc_id):
    doc = get_object_or_404(Document, id=doc_id)
    question = request.POST.get("question", "").strip()
    if question:
        ChatMessage.objects.create(document=doc, role="user", content=question, mode="user")
        result = answer_question(doc, question)
        ChatMessage.objects.create(
            document=doc,
            role="assistant",
            content=result["answer"],
            citations=result["citations"],
            mode=result["mode"],
        )
    return redirect("workspace_doc", doc_id=doc.id)


@require_POST
def delete_document(request, doc_id):
    doc = get_object_or_404(Document, id=doc_id)
    doc.delete()
    return redirect("workspace")


# -------- REST API --------

@api_view(["GET", "POST"])
def api_documents(request):
    if request.method == "GET":
        docs = Document.objects.all()
        return Response(DocumentSerializer(docs, many=True).data)

    serializer = DocumentSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    doc = serializer.save()
    index_document(doc)
    return Response(DocumentSerializer(doc).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def api_ask(request, doc_id):
    doc = get_object_or_404(Document, id=doc_id)
    serializer = AskQuestionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    question = serializer.validated_data["question"]

    ChatMessage.objects.create(document=doc, role="user", content=question, mode="user")
    result = answer_question(doc, question)
    msg = ChatMessage.objects.create(
        document=doc,
        role="assistant",
        content=result["answer"],
        citations=result["citations"],
        mode=result["mode"],
    )
    return Response(ChatMessageSerializer(msg).data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
def api_messages(request, doc_id):
    doc = get_object_or_404(Document, id=doc_id)
    return Response(ChatMessageSerializer(doc.messages.all(), many=True).data)
