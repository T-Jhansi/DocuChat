from rest_framework import serializers
from .models import ChatMessage, Document


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ["id", "title", "source_file", "raw_text", "chunk_count", "created_at"]
        read_only_fields = ["id", "chunk_count", "created_at"]


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = ["id", "role", "content", "citations", "mode", "created_at"]


class AskQuestionSerializer(serializers.Serializer):
    question = serializers.CharField(min_length=2, max_length=1000)
