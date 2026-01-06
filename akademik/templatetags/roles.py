from django import template

register = template.Library()


@register.filter
def has_role(user, role_name: str):
    if not getattr(user, "is_authenticated", False):
        return False
    if role_name == "mahasiswa":
        return hasattr(user, "mahasiswa")
    if role_name == "dosen":
        return hasattr(user, "dosen")
    return False
