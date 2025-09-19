import boto3
from django.conf import settings


class StorageService:
    def __init__(self):
        self.s3 = boto3.client(
            "s3",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )
        self.bucket = settings.AWS_STORAGE_BUCKET_NAME

    def exists(self, key: str) -> bool:
        """
        Verifica si un archivo existe en S3.
        :param key: Nombre del archivo en S3.
        """
        try:
            self.s3.head_object(Bucket=self.bucket, Key=key)
            return True
        except self.s3.exceptions.ClientError:
            return False

    def upload_file(self, key: str, file_obj, mime_type: str) -> bool:
        """
        Sube un archivo directamente a S3 usando boto3.
        :param key: Nombre del archivo en S3.
        :param file_obj: Archivo (bytes o file-like object).
        :param mime_type: Tipo MIME del archivo.
        :return: True si la subida fue exitosa, False en caso contrario.
        """
        try:
            self.s3.upload_fileobj(
                Fileobj=file_obj,
                Bucket=self.bucket,
                Key=key,
                ExtraArgs={"ContentType": mime_type},
            )
            return True
        except Exception:
            return False

    def generate_presigned_put_url(
        self,
        key: str,
        mime_type: str,
        expires_in: int = settings.PRESIGNED_URL_EXPIRATION,
    ) -> str:
        """
        Genera una URL pre-firmada para subir un archivo a S3.
        :param key: Nombre del archivo en S3.
        :param mime_type: Tipo MIME del archivo.
        :param expires_in: Tiempo en segundos para que la URL expire.
        :return: URL pre-firmada.
        """

        return self.s3.generate_presigned_url(
            "put_object",
            Params={"Bucket": self.bucket, "Key": key, "ContentType": mime_type},
            ExpiresIn=expires_in,
        )

    def generate_presigned_get_url(
        self, key: str, expires_in: int = settings.PRESIGNED_URL_EXPIRATION
    ) -> str:
        """
        Genera una URL pre-firmada para descargar un archivo de S3.
        :param key: Nombre del archivo en S3.
        :param expires_in: Tiempo en segundos para que la URL expire.
        :return: URL pre-firmada.
        """

        return self.s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": key},
            ExpiresIn=expires_in,
        )
