from django.urls import path
from . import views

urlpatterns = [
    # ── Public pages ──────────────────────────────────────────────────────────
    path('',                           views.home,              name='home'),
    path('results/<int:session_id>/',  views.results,           name='results'),
    path('history/',                   views.history,           name='history'),
    path('export/<int:session_id>/',   views.export_csv,        name='export_csv'),
    path('delete/<int:session_id>/',   views.delete_session,    name='delete_session'),

    # ── Job Predictor (completely separate feature) ───────────────────────────
    path('predict/',                   views.job_predictor,     name='job_predictor'),
    path('predict/history/',           views.predictor_history, name='predictor_history'),

    # ── Admin login / logout ──────────────────────────────────────────────────
    path('admin-login/',               views.admin_login_view,  name='admin_login'),
    path('admin-logout/',              views.admin_logout_view, name='admin_logout'),

    # ── Protected admin panel ─────────────────────────────────────────────────
    path('admin-panel/',                          views.admin_panel,           name='admin_panel'),
    path('admin-panel/resume/<int:resume_id>/',   views.admin_resume_detail,   name='admin_resume_detail'),
    path('admin-panel/session/<int:session_id>/', views.admin_session_detail,  name='admin_session_detail'),
]