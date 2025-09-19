import os
import django

# Configurar Django antes de importar modelos
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "erp_documents.settings")
django.setup()

from django.contrib.contenttypes.models import ContentType
from documents.models import BusinessEntity, Company, User


def create_user(username, email, first_name, last_name, password="password123"):
    """Crear un usuario con parámetros personalizables"""
    
    # Verificar si el usuario ya existe
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            'email': email,
            'first_name': first_name,
            'last_name': last_name,
            'is_active': True,
            'is_staff': False,
            'is_superuser': False
        }
    )
    
    if created:
        user.set_password(password)
        user.save()
        print(f"✅ Usuario creado: {user.id} - {user.username}")
    else:
        print(f"✅ Usuario ya existe: {user.id} - {user.username}")
    
    return user


def create_users():
    """Crear múltiples usuarios de prueba"""
    users = []
    
    # Usuario 1
    user1 = create_user(
        username="usuario_prueba1",
        email="usuario1@ejemplo.com",
        first_name="Usuario",
        last_name="Uno"
    )
    users.append(user1)
    
    # Usuario 2
    user2 = create_user(
        username="usuario_prueba2",
        email="usuario2@ejemplo.com",
        first_name="Usuario",
        last_name="Dos"
    )
    users.append(user2)
    
    # Usuario 3
    user3 = create_user(
        username="usuario_prueba3",
        email="usuario3@ejemplo.com",
        first_name="Usuario",
        last_name="Tres"
    )
    users.append(user3)
    
    return users


def create_business_entity():
    """Crear una entidad de negocio basada en Company"""
    # Crear o obtener Company usando get_or_create
    company, created = Company.objects.get_or_create(
        name="Empresa Ejemplo S.A.",
        defaults={
            'name': "Empresa Ejemplo S.A."
        }
    )
    
    if created:
        print(f"✅ Company creada: {company.id} - {company.name}")
    else:
        print(f"✅ Company ya existe: {company.id} - {company.name}")
    
    company_content_type = ContentType.objects.get_for_model(Company)

    # Verificar si ya existe esta BusinessEntity
    existing_entity = BusinessEntity.objects.filter(
        content_type=company_content_type, object_id=company.id
    ).first()

    if existing_entity:
        print(f"✅ BusinessEntity ya existe: {existing_entity.id}")
        print(f"   Referencia: {existing_entity.content_object}")
        return existing_entity

    # Crear nueva BusinessEntity
    business_entity = BusinessEntity.objects.create(
        content_type=company_content_type, object_id=company.id
    )

    print(f"✅ BusinessEntity creada: {business_entity.id}")
    print(f"   Referencia: {business_entity.content_object}")
    print(f"   Company ID: {company.id}")
    print(f"   Para API usar: entity_type='company', entity_id='{company.id}'")

    return business_entity


def main():
    """Función principal que crea usuarios y entidad de negocio"""
    print("=== Creando datos de prueba ===")
    
    # Crear usuarios
    users = create_users()
    
    # Crear entidad de negocio
    business_entity = create_business_entity()
    
    print("\n=== Resumen ===")
    print("Usuarios creados:")
    for i, user in enumerate(users, 1):
        print(f"  Usuario {i}: {user.username} (ID: {user.id})")
    print(f"BusinessEntity: {business_entity.id}")
    print(f"Company: {business_entity.content_object.name}")


if __name__ == "__main__":
    main()