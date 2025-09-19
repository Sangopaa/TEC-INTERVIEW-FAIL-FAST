import uuid


def is_valid_uuid(val: str) -> bool:
    """
    Check if a given string is a valid UUID.
    param: val: The string to check.
    return: True if the string is a valid UUID, False otherwise.
    """

    try:
        uuid.UUID(str(val))
        return True
    except ValueError:
        return False
