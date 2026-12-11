from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from academics.models import Enrollment
from students.models import Student
from .models import AttendanceRecord, ClassSession


def is_faculty_or_admin(user):
    return user.is_authenticated and (
        user.is_superuser
        or user.groups.filter(name="Faculty").exists()
    )


@login_required(login_url="dashboard:login")
def session_list(request):
    # Students are redirected straight to their read-only attendance report
    if not is_faculty_or_admin(request.user):
        return redirect("attendance:report")

    sessions = ClassSession.objects.select_related("subject").order_by(
        "-session_date", "start_time"
    )
    return render(
        request,
        "attendance/session_list.html",
        {
            "sessions": sessions,
            "can_take_attendance": True,
        },
    )


@login_required(login_url="dashboard:login")
def take_attendance(request, session_id):
    if not is_faculty_or_admin(request.user):
        messages.error(
            request, "Students are only authorized to view attendance, not record it."
        )
        return redirect("attendance:report")

    session = get_object_or_404(
        ClassSession.objects.select_related("subject"), pk=session_id
    )

    enrollments = list(
        Enrollment.objects.filter(
            subject=session.subject,
            academic_year=session.academic_year,
            status="enrolled",
        )
        .select_related("student")
        .order_by("student__student_id")
    )

    existing_records = {
        record.student_id: record
        for record in AttendanceRecord.objects.filter(class_session=session)
    }

    for enrollment in enrollments:
        record = existing_records.get(enrollment.student_id)
        enrollment.current_status = record.status if record else ""

    allowed_statuses = {value for value, label in AttendanceRecord.STATUS_CHOICES}

    if request.method == "POST":
        if not enrollments:
            messages.error(
                request,
                "No students are enrolled in this subject for this academic year.",
            )
            return redirect("attendance:take_attendance", session_id=session.pk)

        submitted_statuses = {}
        for enrollment in enrollments:
            student_pk = enrollment.student.pk
            status = request.POST.get(f"status_{student_pk}", "")
            if status not in allowed_statuses:
                messages.error(
                    request, "Please select a valid attendance status for every student."
                )
                return render(
                    request,
                    "attendance/take_attendance.html",
                    {"session": session, "enrollments": enrollments},
                )
            submitted_statuses[student_pk] = status

        with transaction.atomic():
            for enrollment in enrollments:
                student_pk = enrollment.student.pk
                AttendanceRecord.objects.update_or_create(
                    class_session=session,
                    student=enrollment.student,
                    defaults={
                        "status": submitted_statuses[student_pk],
                        "recording_method": "manual",
                    },
                )

        messages.success(
            request, f"Attendance saved successfully for {len(enrollments)} students."
        )
        return redirect("attendance:take_attendance", session_id=session.pk)

    return render(
        request,
        "attendance/take_attendance.html",
        {"session": session, "enrollments": enrollments},
    )


@login_required(login_url="dashboard:login")
def attendance_report(request):
    can_manage = is_faculty_or_admin(request.user)
    enrollments = (
        Enrollment.objects.filter(status="enrolled")
        .select_related("student", "subject")
        .order_by("student__student_id", "subject__subject_code")
    )

    matched_student = None
    if not can_manage:
        matched_student = Student.objects.filter(
            student_id__iexact=request.user.username
        ).first()
        if matched_student:
            enrollments = enrollments.filter(student=matched_student)
        else:
            enrollments = enrollments.none()

    report_rows = []
    total_all = 0
    attended_all = 0

    for enrollment in enrollments:
        records = AttendanceRecord.objects.filter(
            student=enrollment.student,
            class_session__subject=enrollment.subject,
            class_session__academic_year=enrollment.academic_year,
        ).exclude(status="excused")

        total_classes = records.count()
        attended_classes = records.filter(status__in=["present", "late"]).count()
        total_all += total_classes
        attended_all += attended_classes

        percentage = (
            round(attended_classes / total_classes * 100, 2)
            if total_classes > 0
            else None
        )

        report_rows.append(
            {
                "student_id": enrollment.student.student_id,
                "student_name": enrollment.student.full_name,
                "subject_code": enrollment.subject.subject_code,
                "subject_name": enrollment.subject.subject_name,
                "academic_year": enrollment.academic_year,
                "attended_classes": attended_classes,
                "total_classes": total_classes,
                "percentage": percentage,
            }
        )

    overall_percentage = (
        round((attended_all / total_all) * 100, 2) if total_all > 0 else None
    )
    if overall_percentage is None:
        attendance_theme = "neutral"
    elif overall_percentage < 75:
        attendance_theme = "danger"
    else:
        attendance_theme = "success"

    return render(
        request,
        "attendance/attendance_report.html",
        {
            "report_rows": report_rows,
            "overall_percentage": overall_percentage,
            "attendance_theme": attendance_theme,
            "can_manage": can_manage,
            "matched_student": matched_student,
        },
    )