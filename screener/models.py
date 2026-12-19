from django.db import models
from django.utils import timezone


class ScreeningSession(models.Model):
    job_title       = models.CharField(max_length=200, default="Untitled Role")
    job_description = models.TextField()
    created_at      = models.DateTimeField(default=timezone.now)
    total_resumes   = models.IntegerField(default=0)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.job_title} — {self.created_at.strftime('%d %b %Y')}"


class ResumeResult(models.Model):
    session          = models.ForeignKey(
                         ScreeningSession,
                         on_delete=models.CASCADE,
                         related_name='results'
                       )
    filename         = models.CharField(max_length=255)
    email            = models.CharField(max_length=200, default='Not found')
    phone            = models.CharField(max_length=50,  default='Not found')
    experience       = models.CharField(max_length=100, default='Not specified')
    skills_found     = models.TextField(default='')
    ai_score         = models.FloatField(default=0.0)
    keyword_score    = models.FloatField(default=0.0)
    final_score      = models.FloatField(default=0.0)
    match_label      = models.CharField(max_length=50, default='')
    keywords_found   = models.TextField(default='')
    keywords_missing = models.TextField(default='')
    rank             = models.IntegerField(default=0)

    class Meta:
        ordering = ['rank']

    def __str__(self):
        return f"{self.filename} — {self.final_score}%"

    @property
    def skills_list(self):
        return [s.strip() for s in self.skills_found.split(',') if s.strip()]

    @property
    def keywords_found_list(self):
        return [k.strip() for k in self.keywords_found.split(',') if k.strip()]

    @property
    def keywords_missing_list(self):
        return [k.strip() for k in self.keywords_missing.split(',') if k.strip()]

    @property
    def score_int(self):
        return int(self.final_score)


# ── NEW MODEL: Job Prediction ─────────────────────────────────────────────────
# Completely separate from resume screening.
# A recruiter pastes a candidate's skills/bio and gets back
# a list of job roles that best fit that candidate.
class JobPrediction(models.Model):
    """
    Stores each job prediction request made by a recruiter.

    WHY a separate model?
      Job prediction is a different workflow from screening:
        - Screening: JD + many resumes → ranked candidates
        - Prediction: one candidate's skills → suggested job roles
      Keeping them in separate DB tables keeps the code clean
      and the history pages separate.
    """
    candidate_name   = models.CharField(max_length=200, default='Unknown')
    candidate_skills = models.TextField()             # Raw skills/bio text entered
    predicted_roles  = models.TextField(default='')   # JSON-like comma separated results
    top_role         = models.CharField(max_length=200, default='')
    confidence_score = models.FloatField(default=0.0) # 0-100
    created_at       = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.candidate_name} → {self.top_role}"

    @property
    def roles_list(self):
        """Returns predicted roles as a Python list."""
        import json
        try:
            return json.loads(self.predicted_roles)
        except Exception:
            return [r.strip() for r in self.predicted_roles.split(',') if r.strip()]