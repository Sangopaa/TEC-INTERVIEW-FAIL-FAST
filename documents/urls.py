from django.urls import path
from .views import (
    DocumentUploadView,
    DocumentDownloadView,
    DocumentApproveView,
    DocumentRejectView,
)

urlpatterns = [
    path("", DocumentUploadView.as_view(), name="document-upload"),
    path(
        "<uuid:document_id>/download/",
        DocumentDownloadView.as_view(),
        name="document-download",
    ),
    path(
        "<str:document_id>/approve/",
        DocumentApproveView.as_view(),
        name="document-approve",
    ),
    path(
        "<str:document_id>/reject/",
        DocumentRejectView.as_view(),
        name="document-reject",
    ),
]
