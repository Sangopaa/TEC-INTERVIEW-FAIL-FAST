from typing import Dict, Any, Tuple, Optional, Union
from django.contrib.contenttypes.models import ContentType

from django.db import transaction
from rest_framework.response import Response
from rest_framework import status

from documents.models import (
    BusinessEntity,
    Document,
    Company,
    ValidationFlow,
    ValidationStep,
)
from erp_documents.utils.uuid import is_valid_uuid
from .storage import StorageService

from documents.models import User


class DocumentService:
    def __init__(self):
        self.storage = StorageService()

    def create_document(self, data: Dict[str, Any], user: User) -> Response:
        """
        Maneja la creación completa de un documento con validaciones
        """
        try:
            validation_error = self._validate_required_fields(data)
            if validation_error:
                return validation_error

            company_result = self._get_company(data["company_id"])
            if isinstance(company_result, Response):
                return company_result
            company = company_result

            entity_result = self._validate_entity_data(data["entity"])
            if isinstance(entity_result, Response):
                return entity_result
            content_type, entity_id = entity_result

            doc_validation_error = self._validate_document_data(data["document"])
            if doc_validation_error:
                return doc_validation_error

            duplicate_error = self._check_duplicates(data["document"]["bucket_key"])
            if duplicate_error:
                return duplicate_error

            return self._create_document_with_validation(
                data, company, content_type, entity_id, user
            )

        except Exception as e:
            return Response(
                {"error": f"Internal server error: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def _validate_required_fields(self, data: Dict[str, Any]) -> Optional[Response]:
        """Valida que todos los campos requeridos estén presentes"""
        required_fields = ["company_id", "entity", "document"]

        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            return Response(
                {"error": f"Missing required fields: {', '.join(missing_fields)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return None

    def _get_company(self, company_id: str) -> Union[Company, Response]:
        """Valida company_id y retorna la instancia de Company"""
        if not is_valid_uuid(company_id):
            return Response(
                {"error": "Invalid company_id format"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            return Company.objects.get(id=company_id)
        except Company.DoesNotExist:
            return Response(
                {"error": "Company not found"}, status=status.HTTP_404_NOT_FOUND
            )

    def _validate_entity_data(
        self, entity_data: Dict[str, Any]
    ) -> Union[Tuple[ContentType, str], Response]:
        """Valida los datos de entity y retorna content_type y entity_id"""
        entity_type = entity_data.get("entity_type")
        entity_id = entity_data.get("entity_id")

        if not entity_type or not entity_id:
            return Response(
                {"error": "entity_type and entity_id are required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not is_valid_uuid(entity_id):
            return Response(
                {"error": "Invalid entity_id format"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            content_type = ContentType.objects.get(model=entity_type)
            return content_type, entity_id
        except ContentType.DoesNotExist:
            return Response(
                {"error": f"Entity type '{entity_type}' not found"},
                status=status.HTTP_400_BAD_REQUEST,
            )

    def _validate_document_data(self, doc_data: Dict[str, Any]) -> Optional[Response]:
        """Valida los datos del documento"""
        required_doc_fields = ["name", "mime_type", "size_bytes", "bucket_key"]

        missing_fields = [
            field for field in required_doc_fields if field not in doc_data
        ]
        if missing_fields:
            return Response(
                {"error": f"Missing document fields: {', '.join(missing_fields)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return None

    def _check_duplicates(self, bucket_key: str) -> Optional[Response]:
        """Verifica si ya existe un documento con el mismo bucket_key"""
        existing_document = Document.objects.filter(bucket_key=bucket_key).first()
        if existing_document:
            return Response(
                {
                    "error": f"Document with bucket_key '{bucket_key}' already exists",
                    "existing_document_id": str(existing_document.id),
                },
                status=status.HTTP_409_CONFLICT,
            )

        if self.storage.exists(bucket_key):
            return Response(
                {"error": "File already exists in storage"},
                status=status.HTTP_409_CONFLICT,
            )
        return None

    def _create_document_with_validation(
        self,
        data: Dict[str, Any],
        company: Company,
        content_type: ContentType,
        entity_id: str,
        user: User,
    ) -> Response:
        """Crea el documento y el flujo de validación en una transacción atómica"""
        doc_data = data["document"]
        bucket_key = doc_data["bucket_key"]

        with transaction.atomic():
            business_entity, created = BusinessEntity.objects.get_or_create(
                content_type=content_type, object_id=entity_id
            )

            document = Document.objects.create(
                company=company,
                entity=business_entity,
                name=doc_data["name"],
                mime_type=doc_data["mime_type"],
                size_bytes=doc_data["size_bytes"],
                bucket_key=bucket_key,
                created_by=user,
                validation_status=None,
            )

            validation_error = self._create_validation_flow_if_enabled(
                document, data.get("validation_flow")
            )
            if validation_error:
                return validation_error

            upload_url = self.storage.generate_presigned_put_url(
                key=bucket_key, mime_type=doc_data["mime_type"]
            )

            return Response(
                {
                    "document_id": str(document.id),
                    "upload_url": upload_url,
                    "bucket_key": bucket_key,
                    "message": "Document metadata saved. Use upload_url to upload file.",
                    "validation_status": document.validation_status,
                },
                status=status.HTTP_201_CREATED,
            )

    def _create_validation_flow_if_enabled(
        self, document: Document, validation_flow_data: Optional[Dict[str, Any]]
    ) -> Optional[Response]:
        """Crea el flujo de validación si está habilitado"""
        if not validation_flow_data or not validation_flow_data.get("enabled"):
            return None

        validation_flow = ValidationFlow.objects.create(document=document, enabled=True)

        steps_data = validation_flow_data.get("steps", [])

        for step_data in steps_data:
            error_response = self._create_validation_step(validation_flow, step_data)
            if error_response:
                return error_response

        document.validation_status = Document.PENDING
        document.save()

        return None

    def _create_validation_step(
        self, validation_flow: ValidationFlow, step_data: Dict[str, Any]
    ) -> Optional[Response]:
        """Crea un paso individual del flujo de validación"""
        approver_user_id = step_data.get("approver_user_id")
        order = step_data.get("order")

        if not approver_user_id:
            return Response(
                {"error": "approver_user_id is required for validation steps"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not is_valid_uuid(approver_user_id):
            return Response(
                {
                    "error": f"Invalid UUID format for approver_user_id: {approver_user_id}"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            approver = User.objects.get(id=approver_user_id)
            ValidationStep.objects.create(
                flow=validation_flow,
                order=order,
                approver=approver,
            )
            return None
        except User.DoesNotExist:
            return Response(
                {"error": f"Approver user {approver_user_id} not found"},
                status=status.HTTP_400_BAD_REQUEST,
            )

    def get_document_download_url(self, document_id: str) -> Response:
        """Genera URL de descarga para un documento"""
        try:
            if not is_valid_uuid(document_id):
                return Response(
                    {"error": "Invalid document_id format"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            document = Document.objects.get(id=document_id)
            download_url = self.storage.generate_presigned_get_url(document.bucket_key)

            return Response(
                {"download_url": download_url},
                status=status.HTTP_200_OK,
            )
        except Document.DoesNotExist:
            return Response(
                {"error": "Document not found"}, status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {"error": f"Internal server error: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
