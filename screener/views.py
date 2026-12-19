"""
screener/views.py — All Views
------------------------------
VIEWS IN THIS FILE:
  Public views (anyone can access):
    home()             → Resume screening form page
    results()          → Ranked results after screening
    history()          → Past screening sessions
    export_csv()       → Download results as CSV
    delete_session()   → Delete a session
    job_predictor()    → NEW — Predict job roles for a candidate
    predictor_history()→ NEW — Past job predictions

  Protected admin views (login required):
    admin_login_view() → NEW — Custom login page for admin
    admin_logout_view()→ NEW — Logout
    admin_panel()      → Resume database with search
    admin_resume_detail() → Single resume detail
    admin_session_detail()→ Single session detail
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Q, Avg, Max, Count
from django.http import HttpResponse
import pandas as pd
import json
import io

from .forms      import ScreeningForm
from .models     import ScreeningSession, ResumeResult, JobPrediction
from .ml_engine  import analyse_resume
from .job_predictor import predict_jobs, extract_skills_from_text


# ══════════════════════════════════════════════════════════════════════════════
# ADMIN LOGIN / LOGOUT
# ══════════════════════════════════════════════════════════════════════════════

def admin_login_view(request):
    """
    Custom admin login page.
    WHY custom and not Django's /admin/login/?
      Our custom login matches the dark theme of the app.
      Django's built-in login page is styled for the admin dashboard only.

    FLOW:
      GET  → show login form
      POST → authenticate credentials
             if valid staff user  → redirect to admin panel
             if not staff         → show "not authorised" error
             if wrong password    → show "invalid credentials" error
    """
    # If already logged in and is staff, go straight to panel
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('admin_panel')

    error = None

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        user = authenticate(request, username=username, password=password)

        if user is not None:
            if user.is_staff:
                login(request, user)
                # Redirect to the page they originally wanted, or admin panel
                next_url = request.GET.get('next', 'admin_panel')
                return redirect(next_url)
            else:
                # Valid account but not a staff/admin user
                error = 'Your account does not have admin access. Contact the superuser.'
        else:
            error = 'Invalid username or password. Please try again.'

    return render(request, 'screener/admin_login.html', {'error': error})


def admin_logout_view(request):
    """Logs out the admin and redirects to login page."""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('admin_login')


# ══════════════════════════════════════════════════════════════════════════════
# PUBLIC VIEWS
# ══════════════════════════════════════════════════════════════════════════════

def home(request):
    if request.method == 'POST':
        form = ScreeningForm(request.POST, request.FILES)
        if form.is_valid():
            job_title       = form.cleaned_data['job_title']
            job_description = form.cleaned_data['job_description']
            resume_files    = request.FILES.getlist('resumes')

            if not resume_files:
                messages.error(request, 'Please upload at least one resume.')
                return render(request, 'screener/home.html', _home_context(form))

            session = ScreeningSession.objects.create(
                job_title=job_title,
                job_description=job_description,
                total_resumes=len(resume_files),
            )

            results = []
            errors  = []

            for uploaded_file in resume_files:
                try:
                    file_bytes  = uploaded_file.read()
                    result_data = analyse_resume(file_bytes, uploaded_file.name, job_description)
                    results.append(result_data)
                except Exception as e:
                    errors.append(f"{uploaded_file.name}: {str(e)}")

            if not results:
                messages.error(request, 'Could not process any resumes. Check the terminal for errors.')
                session.delete()
                return render(request, 'screener/home.html', _home_context(form))

            results.sort(key=lambda x: x['final_score'], reverse=True)

            for rank, r in enumerate(results, start=1):
                ResumeResult.objects.create(
                    session          = session,
                    filename         = r['filename'],
                    email            = r['email'],
                    phone            = r['phone'],
                    experience       = r['experience'],
                    skills_found     = ', '.join(r['skills_found']),
                    ai_score         = r['ai_score'],
                    keyword_score    = r['keyword_score'],
                    final_score      = r['final_score'],
                    match_label      = r['match_label'],
                    keywords_found   = ', '.join(r['keywords_found']),
                    keywords_missing = ', '.join(r['keywords_missing']),
                    rank             = rank,
                )

            if errors:
                messages.warning(request, f'Some files could not be processed: {"; ".join(errors)}')

            return redirect('results', session_id=session.id)
    else:
        form = ScreeningForm()

    return render(request, 'screener/home.html', _home_context(form))


def _home_context(form):
    return {
        'form': form,
        'score_legend': [
            ('Strong Match', 'strong', '🟢', '75%+ — Fast-track candidate'),
            ('Good Match',   'good',   '🟡', '50–74% — Worth interviewing'),
            ('Partial Match','partial','🔵', '30–49% — Missing some skills'),
            ('Weak Match',   'weak',   '🔴', 'Below 30% — Poor fit'),
        ],
    }


def results(request, session_id):
    session        = get_object_or_404(ScreeningSession, id=session_id)
    resume_results = session.results.all()
    total     = resume_results.count()
    strong    = resume_results.filter(final_score__gte=75).count()
    avg_score = round(sum(r.final_score for r in resume_results) / total, 1) if total else 0
    top_score = resume_results.first().final_score if total else 0
    return render(request, 'screener/results.html', {
        'session': session, 'results': resume_results,
        'total': total, 'strong_matches': strong,
        'avg_score': avg_score, 'top_score': top_score,
    })


def history(request):
    sessions = ScreeningSession.objects.all()
    return render(request, 'screener/history.html', {'sessions': sessions})


def export_csv(request, session_id):
    session = get_object_or_404(ScreeningSession, id=session_id)
    data    = [{
        'Rank': r.rank, 'Filename': r.filename, 'Email': r.email,
        'Phone': r.phone, 'Experience': r.experience,
        'Skills Found': r.skills_found,
        'AI Score (%)': r.ai_score, 'Keyword Score (%)': r.keyword_score,
        'Final Score (%)': r.final_score, 'Match Label': r.match_label,
        'Keywords Found': r.keywords_found, 'Keywords Missing': r.keywords_missing,
    } for r in session.results.all()]
    df       = pd.DataFrame(data)
    buffer   = io.StringIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)
    response = HttpResponse(buffer.read(), content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="screening_{session.job_title.replace(" ","_")}.csv"'
    return response


def delete_session(request, session_id):
    if request.method == 'POST':
        get_object_or_404(ScreeningSession, id=session_id).delete()
        messages.success(request, 'Session deleted.')
    return redirect('history')


# ══════════════════════════════════════════════════════════════════════════════
# NEW: JOB PREDICTOR VIEWS
# ══════════════════════════════════════════════════════════════════════════════

def job_predictor(request):
    """
    Job Role Predictor page.

    WHAT IT DOES:
      Recruiter pastes a candidate's skills, bio, or resume summary.
      The ML engine compares that text against 20 pre-defined job role
      descriptions and returns the top 5 best-fitting roles with scores.

    COMPLETELY SEPARATE from resume screening:
      - Different URL (/predict/)
      - Different model (JobPrediction, not ResumeResult)
      - Different algorithm direction (candidate → roles, not resume → JD)
      - Different history page

    POST flow:
      1. Get candidate name + skills text from form
      2. Run predict_jobs() from job_predictor.py
      3. Save prediction to JobPrediction table
      4. Render results on same page (no redirect needed — simpler UX)
    """
    prediction_results = None
    detected_skills    = []
    saved_prediction   = None
    error              = None

    if request.method == 'POST':
        candidate_name   = request.POST.get('candidate_name', '').strip() or 'Unknown'
        candidate_skills = request.POST.get('candidate_skills', '').strip()

        if not candidate_skills:
            error = 'Please enter the candidate skills or bio text.'
        elif len(candidate_skills.split()) < 5:
            error = 'Please enter at least 5 words describing the candidate.'
        else:
            try:
                # Run ML prediction
                prediction_results = predict_jobs(candidate_skills, top_n=5)
                detected_skills    = extract_skills_from_text(candidate_skills)

                if prediction_results:
                    top = prediction_results[0]

                    # Save to database
                    saved_prediction = JobPrediction.objects.create(
                        candidate_name   = candidate_name,
                        candidate_skills = candidate_skills,
                        predicted_roles  = json.dumps([p['role'] for p in prediction_results]),
                        top_role         = top['role'],
                        confidence_score = top['score'],
                    )
                else:
                    error = 'Could not predict roles. Please enter more detailed skills.'

            except Exception as e:
                error = f'Prediction error: {str(e)}'

    return render(request, 'screener/job_predictor.html', {
        'prediction_results': prediction_results,
        'detected_skills'   : detected_skills,
        'saved_prediction'  : saved_prediction,
        'error'             : error,
        'candidate_name'    : request.POST.get('candidate_name', ''),
        'candidate_skills'  : request.POST.get('candidate_skills', ''),
    })


def predictor_history(request):
    """Shows all past job predictions saved in the database."""
    predictions = JobPrediction.objects.all()
    return render(request, 'screener/predictor_history.html', {'predictions': predictions})


# ══════════════════════════════════════════════════════════════════════════════
# PROTECTED ADMIN PANEL VIEWS
# Uses @login_required so only authenticated staff can access.
# Non-logged-in users are redirected to our custom /admin-login/ page.
# ══════════════════════════════════════════════════════════════════════════════

@login_required(login_url='admin_login')
def admin_panel(request):
    if not request.user.is_staff:
        messages.error(request, 'You do not have admin access.')
        return redirect('home')

    query          = request.GET.get('q', '').strip()
    label_filter   = request.GET.get('label', '')
    session_filter = request.GET.get('session', '')
    sort_by        = request.GET.get('sort', '-final_score')

    valid_sorts = ['final_score','-final_score','filename','-filename','rank','-rank']
    if sort_by not in valid_sorts:
        sort_by = '-final_score'

    resumes = ResumeResult.objects.select_related('session').all()

    if query:
        resumes = resumes.filter(
            Q(filename__icontains=query)          |
            Q(email__icontains=query)              |
            Q(skills_found__icontains=query)       |
            Q(session__job_title__icontains=query) |
            Q(keywords_found__icontains=query)     |
            Q(experience__icontains=query)
        )
    if label_filter:
        resumes = resumes.filter(match_label=label_filter)
    if session_filter:
        resumes = resumes.filter(session_id=session_filter)

    resumes = resumes.order_by(sort_by)

    all_r = ResumeResult.objects.all()
    return render(request, 'screener/admin_panel.html', {
        'resumes'         : resumes,
        'query'           : query,
        'label_filter'    : label_filter,
        'session_filter'  : session_filter,
        'sort_by'         : sort_by,
        'total_resumes'   : all_r.count(),
        'total_sessions'  : ScreeningSession.objects.count(),
        'strong_count'    : all_r.filter(final_score__gte=75).count(),
        'avg_score'       : round(all_r.aggregate(a=Avg('final_score'))['a'] or 0, 1),
        'all_sessions'    : ScreeningSession.objects.all().order_by('-created_at'),
        'result_count'    : resumes.count(),
        'total_predictions': JobPrediction.objects.count(),
    })


@login_required(login_url='admin_login')
def admin_resume_detail(request, resume_id):
    if not request.user.is_staff:
        return redirect('home')

    resume = get_object_or_404(ResumeResult, id=resume_id)

    if request.method == 'POST' and request.POST.get('action') == 'delete':
        resume.delete()
        messages.success(request, f'Resume "{resume.filename}" deleted.')
        return redirect('admin_panel')

    session_resumes = list(resume.session.results.order_by('rank'))
    idx             = next((i for i, r in enumerate(session_resumes) if r.id == resume.id), None)
    return render(request, 'screener/admin_resume_detail.html', {
        'resume'     : resume,
        'prev_resume': session_resumes[idx - 1] if idx and idx > 0 else None,
        'next_resume': session_resumes[idx + 1] if idx is not None and idx < len(session_resumes) - 1 else None,
    })


@login_required(login_url='admin_login')
def admin_session_detail(request, session_id):
    if not request.user.is_staff:
        return redirect('home')

    session = get_object_or_404(ScreeningSession, id=session_id)

    if request.method == 'POST' and request.POST.get('action') == 'delete':
        session.delete()
        messages.success(request, f'Session "{session.job_title}" deleted.')
        return redirect('admin_panel')

    results = session.results.all()
    return render(request, 'screener/admin_session_detail.html', {
        'session': session,
        'results': results,
        'strong' : results.filter(final_score__gte=75).count(),
        'avg'    : round(results.aggregate(a=Avg('final_score'))['a'] or 0, 1),
    })