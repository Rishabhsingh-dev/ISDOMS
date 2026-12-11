def role_flags(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {
            "is_admin_user": False,
            "is_faculty_user": False,
            "is_student_user": False,
        }

    is_admin = bool(user.is_superuser)
    is_faculty = bool(user.groups.filter(name="Faculty").exists())
    is_student = not is_admin and not is_faculty

    return {
        "is_admin_user": is_admin,
        "is_faculty_user": is_faculty,
        "is_student_user": is_student,
    }