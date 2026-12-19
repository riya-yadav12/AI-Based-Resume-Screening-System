"""
screener/forms.py — Django Forms
----------------------------------
WHY DJANGO FORMS?
  Django Forms do three things in one class:
  1. RENDER HTML — form fields as HTML inputs (auto-generated)
  2. VALIDATE — check that required fields aren't empty, file types are valid
  3. CLEAN DATA — give you safe, Python-typed values (not raw strings)

  Without forms, you'd manually write HTML, manually validate, and manually
  parse request.POST and request.FILES. Forms collapse all that into one class.
"""

from django import forms
class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        if isinstance(data, (list, tuple)):
            return [super().clean(d, initial) for d in data]
        return super().clean(data, initial)


class ScreeningForm(forms.Form):
    """
    The main input form. Collects:
      - job_title       : Descriptive name for the screening session
      - job_description : The full JD text pasted by the recruiter
      - resumes         : Multiple uploaded files

    WHY MultipleFileField?
      Django's default FileField only accepts ONE file. We use a custom
      field (defined below) to accept multiple files in one upload widget.
    """

    job_title = forms.CharField(
        max_length=200,
        required=True,
        widget=forms.TextInput(attrs={
            'class'      : 'form-control form-control-lg',
            'placeholder': 'e.g. Senior Python Developer',
            'id'         : 'id_job_title',
        }),
        label='Job Title / Role Name',
        help_text='Give this screening session a name so you can identify it in history.',
    )

    job_description = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            'class'      : 'form-control',
            'rows'       : 8,
            'placeholder': 'Paste the full job description here...\n\nWe are looking for a Python developer with 3+ years experience in Django, REST APIs, PostgreSQL...',
            'id'         : 'id_job_description',
        }),
        label='Job Description',
        help_text='The more detailed the JD, the more accurate the matching.',
    )

    resumes = MultipleFileField(
    required=True,
    widget=MultipleFileInput(attrs={
        'class': 'form-control',
        'accept': '.pdf,.docx,.doc,.txt',
        'id': 'id_resumes',
    }),
    label='Upload Resumes',
    help_text='Select multiple files',
)

    def clean_job_description(self):
        """
        WHY custom clean method?
          Django calls clean_<fieldname>() after basic validation.
          Here we reject job descriptions that are too short — they won't
          produce meaningful match scores (not enough words for TF-IDF).
        """
        jd = self.cleaned_data.get('job_description', '').strip()
        if len(jd.split()) < 20:
            raise forms.ValidationError(
                'Please enter a more detailed job description (at least 20 words). '
                'Short descriptions produce inaccurate match scores.'
            )
        return jd