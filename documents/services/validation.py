from django.db import transaction
from documents.models import Document, ValidationAction, ValidationStep
from django.contrib.auth import get_user_model

User = get_user_model()


class ValidationService:

    @staticmethod
    def approve_document(
        document: Document, actor_user_id: str, reason: str = ""
    ) -> None:

        with transaction.atomic():
            actor = User.objects.get(id=actor_user_id)
            validation_flow = document.validation_flow

            actor_step = validation_flow.steps.filter(approver=actor).first()
            if not actor_step:
                raise ValueError("User is not an approver for this document")

            ValidationAction.objects.create(
                step=actor_step,
                action=ValidationAction.APPROVE,
                actor=actor,
                reason=reason,
            )

            previous_steps = validation_flow.steps.filter(
                order__lt=actor_step.order, status=ValidationStep.PENDING
            )

            for step in previous_steps:
                step.status = ValidationStep.APPROVED
                step.save()

                ValidationAction.objects.create(
                    step=step,
                    action=ValidationAction.APPROVE,
                    actor=actor,
                    reason=f"Auto-approved by higher hierarchy user: {actor.username}",
                )

            actor_step.status = ValidationStep.APPROVED
            actor_step.save()

            if validation_flow.steps.filter(status=ValidationStep.PENDING).count() == 0:
                document.validation_status = Document.APPROVED
                document.save()

    @staticmethod
    def reject_document(
        document: Document, actor_user_id: str, reason: str = ""
    ) -> None:
        with transaction.atomic():
            actor = User.objects.get(id=actor_user_id)
            validation_flow = document.validation_flow

            actor_step = validation_flow.steps.filter(approver=actor).first()
            if not actor_step:
                raise ValueError("User is not an approver for this document")

            ValidationAction.objects.create(
                step=actor_step,
                action=ValidationAction.REJECT,
                actor=actor,
                reason=reason,
            )

            document.validation_status = Document.REJECTED
            document.save()

            actor_step.status = ValidationStep.REJECTED
            actor_step.save()
