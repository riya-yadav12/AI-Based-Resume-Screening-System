"""
screener/admin.py
------------------
ENHANCED Django Admin registration.
Django's built-in /admin/ panel now lets you:
  - Search resumes by filename, email, session name
  - Filter by match label (Strong Match, Good Match, etc.)
  - Filter by date
  - See scores at a glance in the list view
  - Click any result to see full detail
  - Export is handled by our custom admin panel (admin_panel view)

WHY BOTH?
  Django's /admin/ is for database-level management (delete, fix data).
  Our custom /admin-panel/ is for the recruiter-friendly search & review UI.
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import ScreeningSession, ResumeResult


# ── INLINE: Show resume results inside the session admin page ─────────────────
class ResumeResultInline(admin.TabularInline):
    """
    Displays all resumes for a session directly inside the session's admin page.
    No need to navigate away — you see the full batch in one view.
    """
    model   = ResumeResult
    extra   = 0           # Don't show empty extra form rows
    fields  = ('rank', 'filename', 'email', 'final_score', 'match_label')
    readonly_fields = ('rank', 'filename', 'email', 'final_score', 'match_label')
    can_delete = False
    show_change_link = True   # Link to individual result detail page


@admin.register(ScreeningSession)
class ScreeningSessionAdmin(admin.ModelAdmin):
    list_display  = ('job_title', 'total_resumes', 'top_score_display', 'created_at')
    list_filter   = ('created_at',)
    search_fields = ('job_title', 'job_description')
    ordering      = ('-created_at',)
    readonly_fields = ('created_at', 'total_resumes')
    inlines       = [ResumeResultInline]

    def top_score_display(self, obj):
        top = obj.results.order_by('-final_score').first()
        if top:
            color = '#10B981' if top.final_score >= 75 else \
                    '#F59E0B' if top.final_score >= 50 else \
                    '#60A5FA' if top.final_score >= 30 else '#EF4444'
            return format_html(
                '<span style="color:{}; font-weight:600;">{:.1f}%</span>',
                color, top.final_score
            )
        return '—'
    top_score_display.short_description = 'Top Score'


@admin.register(ResumeResult)
class ResumeResultAdmin(admin.ModelAdmin):
    list_display   = ('rank', 'filename', 'session', 'score_display',
                      'match_badge', 'email', 'experience', 'created_display')
    list_filter    = ('match_label', 'session__created_at')
    search_fields  = ('filename', 'email', 'skills_found', 'session__job_title')
    ordering       = ('session', 'rank')
    readonly_fields = ('session', 'filename', 'email', 'phone', 'experience',
                       'skills_found', 'ai_score', 'keyword_score',
                       'final_score', 'match_label', 'rank',
                       'keywords_found', 'keywords_missing')

    fieldsets = (
        ('Resume Info', {
            'fields': ('session', 'filename', 'rank', 'match_label')
        }),
        ('Contact Details', {
            'fields': ('email', 'phone', 'experience')
        }),
        ('Scores', {
            'fields': ('final_score', 'ai_score', 'keyword_score')
        }),
        ('Keywords & Skills', {
            'fields': ('skills_found', 'keywords_found', 'keywords_missing'),
            'classes': ('collapse',),
        }),
    )

    def score_display(self, obj):
        color = '#10B981' if obj.final_score >= 75 else \
                '#F59E0B' if obj.final_score >= 50 else \
                '#60A5FA' if obj.final_score >= 30 else '#EF4444'
        return format_html(
            '<span style="color:{}; font-weight:700;">{:.1f}%</span>',
            color, obj.final_score
        )
    score_display.short_description = 'Score'
    score_display.admin_order_field = 'final_score'

    def match_badge(self, obj):
        colors = {
            'Strong Match': ('#d1fae5', '#065f46'),
            'Good Match':   ('#fef3c7', '#92400e'),
            'Partial Match':('#dbeafe', '#1e40af'),
            'Weak Match':   ('#fee2e2', '#991b1b'),
        }
        bg, fg = colors.get(obj.match_label, ('#f3f4f6', '#374151'))
        return format_html(
            '<span style="background:{};color:{};padding:2px 10px;border-radius:12px;font-size:12px;font-weight:500;">{}</span>',
            bg, fg, obj.match_label
        )
    match_badge.short_description = 'Status'

    def created_display(self, obj):
        return obj.session.created_at.strftime('%d %b %Y')
    created_display.short_description = 'Date'