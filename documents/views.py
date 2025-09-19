from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from django.contrib.auth import get_user_model

from .services.document import DocumentService
from .services.document_validation import DocumentValidationService

User = get_user_model()


class DocumentUploadView(APIView):
    permission_classes = [IsAuthenticated]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.document_service = DocumentService()

    def post(self, request):
        """Create a new document."""
        return self.document_service.create_document(request.data, request.user)


class DocumentDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.document_service = DocumentService()

    def get(self, request, document_id: str):
        """Generate a pre-signed URL for downloading a document."""
        return self.document_service.get_document_download_url(document_id)


class DocumentApproveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, document_id: str):
        return DocumentValidationService.approve_document(document_id, request.data)


class DocumentRejectView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, document_id: str):
        return DocumentValidationService.reject_document(document_id, request.data)
