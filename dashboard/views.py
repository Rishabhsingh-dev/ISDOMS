from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from academics.models import Enrollment, Subject
from attendance.models import AttendanceRecord, ClassSession
from students.models import Student
from .models import Announcement, CampusGroup, Club, ClubPost, StudentMark, SubjectDetail


def is_faculty_or_admin(user):
    return user.is_authenticated and (
        user.is_superuser
        or user.groups.filter(name="Faculty").exists()
    )


MODULE_CATALOG = {
    "students": {
        "title": "Student Management",
        "subtitle": "Centralized student profiles, semester tracking, and department rosters.",
        "icon": "users",
        "status": "Admin Ready",
        "admin_url": "/admin/students/student/",
        "description": "Manage student profiles, rosters, and active status in Django Admin.",
    },
    "academics": {
        "title": "Academic Management",
        "subtitle": "Subjects, credit structures, and yearly student enrollments.",
        "icon": "book-open",
        "status": "Admin Ready",
        "admin_url": "/admin/academics/subject/",
        "description": "Manage subjects and enrollments in Django Admin, or open the Subject Dashboard.",
    },
    "results": {
        "title": "Marks & Results",
        "subtitle": "Internal assessments, gradebooks, and assignment tracking.",
        "icon": "award",
        "status": "Live in Subjects",
        "admin_url": "/admin/dashboard/studentmark/",
        "description": "View subject-wise marks and assignments on the Subject Dashboard or update them in Admin.",
    },
    "achievements": {
        "title": "Student Achievements",
        "subtitle": "Hackathons, certifications, research papers, and co-curricular milestones.",
        "icon": "trophy",
        "status": "Coming Soon",
        "admin_url": None,
        "description": "Track verified student accomplishments, internships, and skill badges.",
    },
    "analytics": {
        "title": "Reports & Analytics",
        "subtitle": "Cohort trends, attendance insights, and outcome dashboards.",
        "icon": "bar-chart-3",
        "status": "Coming Soon",
        "admin_url": None,
        "description": "Cross-module analytics combining attendance consistency and subject performance.",
    },
    "settings": {
        "title": "Platform Settings",
        "subtitle": "Academic year defaults, institution preferences, and role access.",
        "icon": "settings",
        "status": "Admin Ready",
        "admin_url": "/admin/",
        "description": "Configure users, groups (Student / Faculty), clubs, and academic settings in Admin.",
    },
}


def home(request):
    today = timezone.localdate()
    total_students = Student.objects.count()
    active_students = Student.objects.filter(is_active=True).count()
    total_subjects = Subject.objects.count()
    active_subjects = Subject.objects.filter(is_active=True).count()
    total_enrollments = Enrollment.objects.filter(status="enrolled").count()
    total_sessions = ClassSession.objects.count()
    today_sessions = ClassSession.objects.filter(session_date=today).count()

    attendance_agg = AttendanceRecord.objects.aggregate(
        total=Count("id"),
        attended=Count("id", filter=Q(status__in=["present", "late", "excused"])),
    )
    total_records = attendance_agg["total"] or 0
    attended_records = attendance_agg["attended"] or 0
    attendance_rate = (
        round((attended_records / total_records) * 100, 1) if total_records > 0 else None
    )

    return render(
        request,
        "dashboard/home.html",
        {
            "today": today,
            "total_students": total_students,
            "active_students": active_students,
            "total_subjects": total_subjects,
            "active_subjects": active_subjects,
            "total_enrollments": total_enrollments,
            "total_sessions": total_sessions,
            "today_sessions": today_sessions,
            "attendance_rate": attendance_rate,
            "total_records": total_records,
            "recent_students": Student.objects.order_by("-created_at")[:5],
            "recent_sessions": ClassSession.objects.select_related("subject").order_by(
                "-session_date", "-start_time"
            )[:5],
            "recent_enrollments": Enrollment.objects.select_related("subject", "student").order_by(
                "-enrolled_on", "-id"
            )[:5],
        },
    )


def portal_login(request):
    role = request.POST.get("role") or request.GET.get("role", "student")
    if role not in {"student", "faculty", "admin"}:
        role = "student"

    error = None
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)

        if user is None:
            error = "Invalid username or password."
        elif role == "admin" and not user.is_superuser:
            error = "Only Administrators can sign in here."
        elif role == "faculty" and not user.groups.filter(name="Faculty").exists():
            error = "This account is not a Faculty account."
        elif role == "student" and (
            user.is_superuser or user.groups.filter(name="Faculty").exists()
        ):
            error = "Please use the Faculty or Admin tab for this account."
        else:
            login(request, user)
            if role == "admin":
                return redirect("/admin/")
            return redirect("dashboard:home")

    return render(request, "dashboard/login.html", {"role": role, "error": error})


@require_POST
def portal_logout(request):
    logout(request)
    return redirect("dashboard:login")


@login_required(login_url="dashboard:login")
def subject_dashboard(request):
    can_manage = is_faculty_or_admin(request.user)
    subjects = Subject.objects.filter(is_active=True).select_related("detail").order_by("subject_code")
    matched_student = None
    if not can_manage:
        matched_student = Student.objects.filter(student_id__iexact=request.user.username).first()

    subject_rows = []
    for subj in subjects:
        detail = getattr(subj, "detail", None)
        mark_obj = None
        att_pct = None

        if matched_student:
            mark_obj = StudentMark.objects.filter(student=matched_student, subject=subj).first()
            records = AttendanceRecord.objects.filter(
                student=matched_student, class_session__subject=subj
            ).exclude(status="excused")
            total = records.count()
            if total > 0:
                att_pct = round(records.filter(status__in=["present", "late"]).count() / total * 100, 1)

        subject_rows.append(
            {
                "subject": subj,
                "faculty_name": detail.faculty_name if detail else "TBA",
                "assignment_title": detail.assignment_title if detail and detail.assignment_title else "No active assignment",
                "assignment_due": detail.assignment_due if detail else None,
                "mark": mark_obj,
                "attendance_pct": att_pct,
            }
        )

    return render(
        request,
        "dashboard/subjects.html",
        {
            "subject_rows": subject_rows,
            "can_manage": can_manage,
            "matched_student": matched_student,
        },
    )


@login_required(login_url="dashboard:login")
def groups_view(request):
    can_manage = is_faculty_or_admin(request.user)

    if request.method == "POST" and can_manage:
        action = request.POST.get("action")
        if action == "create_group":
            name = request.POST.get("name", "").strip()
            desc = request.POST.get("description", "").strip()
            if name:
                CampusGroup.objects.get_or_create(name=name, defaults={"description": desc})
                messages.success(request, f"Group '{name}' created.")
        elif action == "post_announcement":
            group_id = request.POST.get("group_id")
            title = request.POST.get("title", "").strip()
            message_text = request.POST.get("message", "").strip()
            is_pinned = request.POST.get("is_pinned") == "on"
            if group_id and title and message_text:
                group = get_object_or_404(CampusGroup, pk=group_id)
                Announcement.objects.create(
                    group=group,
                    title=title,
                    message=message_text,
                    posted_by=request.user,
                    is_pinned=is_pinned,
                )
                messages.success(request, "Announcement posted.")
        return redirect("dashboard:groups")

    selected_group_id = request.GET.get("group")
    groups = CampusGroup.objects.all()
    announcements = Announcement.objects.select_related("group", "posted_by")
    if selected_group_id:
        announcements = announcements.filter(group_id=selected_group_id)

    return render(
        request,
        "dashboard/groups.html",
        {
            "groups": groups,
            "announcements": announcements,
            "selected_group_id": selected_group_id,
            "can_manage": can_manage,
        },
    )


@login_required(login_url="dashboard:login")
def clubs_list(request):
    can_manage = is_faculty_or_admin(request.user)
    if request.method == "POST" and can_manage:
        name = request.POST.get("name", "").strip()
        category = request.POST.get("category", "Technical").strip()
        lead_name = request.POST.get("lead_name", "").strip()
        description = request.POST.get("description", "").strip()
        if name and description:
            Club.objects.get_or_create(
                slug=slugify(name),
                defaults={
                    "name": name,
                    "category": category,
                    "lead_name": lead_name,
                    "description": description,
                },
            )
            messages.success(request, f"Club '{name}' added.")
        return redirect("dashboard:clubs")

    clubs = Club.objects.filter(is_active=True).annotate(post_count=Count("posts"))
    return render(
        request,
        "dashboard/clubs.html",
        {"clubs": clubs, "can_manage": can_manage},
    )


@login_required(login_url="dashboard:login")
def club_channel(request, club_slug):
    club = get_object_or_404(Club, slug=club_slug, is_active=True)
    can_manage = is_faculty_or_admin(request.user)

    if request.method == "POST" and can_manage:
        title = request.POST.get("title", "").strip()
        content = request.POST.get("content", "").strip()
        if title and content:
            ClubPost.objects.create(
                club=club, title=title, content=content, author=request.user
            )
            messages.success(request, "Update posted to club channel.")
        return redirect("dashboard:club_channel", club_slug=club.slug)

    posts = club.posts.select_related("author")
    return render(
        request,
        "dashboard/club_detail.html",
        {"club": club, "posts": posts, "can_manage": can_manage},
    )


def module_placeholder(request, module_slug):
    module = MODULE_CATALOG.get(module_slug)
    if not module:
        raise Http404("Module not found")
    return render(
        request,
        "dashboard/module_placeholder.html",
        {
            "module_slug": module_slug,
            "module": module,
            "today": timezone.localdate(),
            "stats": {
                "students": Student.objects.count(),
                "subjects": Subject.objects.count(),
                "enrollments": Enrollment.objects.count(),
                "sessions": ClassSession.objects.count(),
            },
        },
    )