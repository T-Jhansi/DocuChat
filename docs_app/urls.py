from django.urls import path
from . import views

urlpatterns = [
    path("", views.workspace, name="workspace"),
    path("doc/<int:doc_id>/", views.workspace, name="workspace_doc"),
    path("upload/", views.upload_document, name="upload_document"),
    path("doc/<int:doc_id>/ask/", views.ask_web, name="ask_web"),
    path("doc/<int:doc_id>/delete/", views.delete_document, name="delete_document"),
    # REST API
    path("api/documents/", views.api_documents, name="api_documents"),
    path("api/documents/<int:doc_id>/ask/", views.api_ask, name="api_ask"),
    path("api/documents/<int:doc_id>/messages/", views.api_messages, name="api_messages"),
]
