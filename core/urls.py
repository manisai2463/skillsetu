from django.urls import path
from django.views.generic import TemplateView
from .views import (
    HomeView, StudentDashboardView, FacultyDashboardView,
    RecruiterDashboardView, PlacementAdminDashboardView, InternalPageView,
)

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("about/", TemplateView.as_view(template_name="public/about.html"), name="about"),
    path("features/", TemplateView.as_view(template_name="public/features.html"), name="features"),
    path("opportunities/", TemplateView.as_view(template_name="public/opportunities.html"), name="public_opportunities"),
    path("contact/", TemplateView.as_view(template_name="public/contact.html"), name="contact"),
    path("passport/<uuid:uuid>/", __import__("skills.views", fromlist=["PassportPublicView"]).PassportPublicView.as_view(), name="public_passport"),

    path("student/dashboard/", StudentDashboardView.as_view(), name="student_dashboard"),
    path("faculty/dashboard/", FacultyDashboardView.as_view(), name="faculty_dashboard"),
    path("recruiter/dashboard/", RecruiterDashboardView.as_view(), name="recruiter_dashboard"),
    path("placement-admin/dashboard/", PlacementAdminDashboardView.as_view(), name="admin_dashboard"),

    path("student/<str:page>/", InternalPageView.as_view(), name="student_page"),
    path("faculty/<str:page>/", InternalPageView.as_view(), name="faculty_page"),
    path("recruiter/<str:page>/", InternalPageView.as_view(), name="recruiter_page"),
    path("placement-admin/<str:page>/", InternalPageView.as_view(), name="admin_page"),
]
