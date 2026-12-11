from django.conf import settings
from django.db import models
from academics.models import Subject
from students.models import Student


class CampusGroup(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Announcement(models.Model):
    group = models.ForeignKey(
        CampusGroup, on_delete=models.CASCADE, related_name="announcements"
    )
    title = models.CharField(max_length=150)
    message = models.TextField()
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    is_pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_pinned", "-created_at"]

    def __str__(self):
        return f"{self.group.name}: {self.title}"


class Club(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True)
    category = models.CharField(max_length=60, default="Technical")
    description = models.TextField()
    lead_name = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class ClubPost(models.Model):
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="posts")
    title = models.CharField(max_length=150)
    content = models.TextField()
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.club.name} — {self.title}"


class SubjectDetail(models.Model):
    subject = models.OneToOneField(
        Subject, on_delete=models.CASCADE, related_name="detail"
    )
    faculty_name = models.CharField(max_length=120)
    assignment_title = models.CharField(max_length=150, blank=True)
    assignment_due = models.DateField(null=True, blank=True)
    max_marks = models.PositiveSmallIntegerField(default=100)

    def __str__(self):
        return f"{self.subject.subject_code} — {self.faculty_name}"


class StudentMark(models.Model):
    ASSIGNMENT_STATUS = [
        ("pending", "Pending"),
        ("submitted", "Submitted"),
        ("graded", "Graded"),
    ]

    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name="marks"
    )
    subject = models.ForeignKey(
        Subject, on_delete=models.CASCADE, related_name="student_marks"
    )
    marks_obtained = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    max_marks = models.PositiveSmallIntegerField(default=100)
    assignment_status = models.CharField(
        max_length=12, choices=ASSIGNMENT_STATUS, default="pending"
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "subject"], name="uniq_student_subject_mark"
            )
        ]

    def __str__(self):
        return f"{self.student.student_id} - {self.subject.subject_code}: {self.marks_obtained}/{self.max_marks}"
