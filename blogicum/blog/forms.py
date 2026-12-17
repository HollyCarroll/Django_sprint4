from django import forms
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Comment, Post

User = get_user_model()


class PostForm(forms.ModelForm):
    """Форма создания и редактирования публикации."""

    class Meta:
        model = Post
        """ Автора подставляет view, а флаг публикации меняет только админ."""
        exclude = ('author', 'is_published')
        widgets = {
            'pub_date': forms.DateTimeInput(
                attrs={'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'text': forms.Textarea(attrs={'rows': 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['pub_date'].required = False
        self.fields['pub_date'].input_formats = ['%Y-%m-%dT%H:%M']

    def clean_pub_date(self):
        pub_date = self.cleaned_data.get('pub_date')

        if pub_date is None:
            return timezone.now()

        # if not self.instance.pk and pub_date < timezone.now():
        #     raise forms.ValidationError(
        #         'Дата публикации не может быть в прошлом.')

        return pub_date


class CommentForm(forms.ModelForm):
    """Форма комментария."""

    class Meta:
        model = Comment
        fields = ('text',)
        widgets = {
            'text': forms.Textarea(attrs={'rows': 3}),
        }


class ProfileForm(forms.ModelForm):
    """Форма редактирования профиля."""

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email')
