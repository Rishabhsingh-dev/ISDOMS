from django.urls import path
from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.home, name="home"),
    path("login/", views.portal_login, name="login"),
    path("logout/", views.portal_logout, name="logout"),
    path("subjects/", views.subject_dashboard, name="subjects"),
    path("groups/", views.groups_view, name="groups"),
    path("clubs/", views.clubs_list, name="clubs"),
    path("clubs/<slug:club_slug>/", views.club_channel, name="club_channel"),
    path("modules/<slug:module_slug>/", views.module_placeholder, name="module_placeholder"),
]