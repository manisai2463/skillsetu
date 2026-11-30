from django.shortcuts import render

# Create your views here.
from django.views.generic import TemplateView
from django.shortcuts import get_object_or_404
from accounts.models import StudentProfile
from io import BytesIO
import base64
import qrcode


class PassportPublicView(TemplateView):
    template_name = "skills/passport_public.html"

    def get_context_data(self, **kwargs):
        profile = get_object_or_404(StudentProfile, passport_uuid=kwargs["uuid"])
        context = super().get_context_data(**kwargs)
        context["profile"] = profile
        context["skills"] = profile.student_skills.filter(
            verification_status="Verified",
            verified_by__isnull=False,
        ).select_related("skill")
        qr = qrcode.make(f"{self.request.build_absolute_uri()}")
        output = BytesIO()
        qr.save(output, format="PNG")
        context["qr"] = base64.b64encode(output.getvalue()).decode()
        return context
