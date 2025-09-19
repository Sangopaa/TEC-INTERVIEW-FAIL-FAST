from rest_framework.response import Response
from rest_framework import status
from erp_documents.utils.uuid import is_valid_uuid
from documents.models import Document
from .validation import ValidationService


class DocumentValidationService:
    @staticmethod
    def validate_request_data(data):
        """Validate common request data for approve/reject operations."""
        actor_user_id = data.get("actor_user_id")
        reason = data.get("reason", "")

        if not actor_user_id or not is_valid_uuid(actor_user_id):
            return None, Response(
                {"error": "Valid actor_user_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return {"actor_user_id": actor_user_id, "reason": reason}, None

    @staticmethod
    def get_document_for_validation(document_id):
        """Get document and validate it's in pending status."""
        try:
            document = Document.objects.get(id=document_id)

            if document.validation_status != Document.PENDING:
                return None, Response(
                    {"error": "Document is not in pending validation status"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            return document, None

        except Document.DoesNotExist:
            return None, Response(
                {"error": "Document not found"}, status=status.HTTP_404_NOT_FOUND
            )

    @staticmethod
    def approve_document(document_id, request_data):
        """Approve a document."""
        try:
            validated_data, error_response = (
                DocumentValidationService.validate_request_data(request_data)
            )
            if error_response:
                return error_response

            document, error_response = (
                DocumentValidationService.get_document_for_validation(document_id)
            )
            if error_response:
                return error_response

            ValidationService.approve_document(
                document, validated_data["actor_user_id"], validated_data["reason"]
            )

            return Response(
                {"message": "Document approved successfully"},
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            return Response(
                {"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @staticmethod
    def reject_document(document_id, request_data):
        """Reject a document."""
        try:
            validated_data, error_response = (
                DocumentValidationService.validate_request_data(request_data)
            )
            if error_response:
                return error_response

            document, error_response = (
                DocumentValidationService.get_document_for_validation(document_id)
            )
            if error_response:
                return error_response

            ValidationService.reject_document(
                document, validated_data["actor_user_id"], validated_data["reason"]
            )

            return Response(
                {"message": "Document rejected successfully"},
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            return Response(
                {"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
