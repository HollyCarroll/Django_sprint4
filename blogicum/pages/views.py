from django.shortcuts import render
from django.views.generic import TemplateView


class AboutPage(TemplateView):
    """Страница «О проекте»."""

    template_name = 'pages/about.html'


class RulesPage(TemplateView):
    """Страница «Правила»."""

    template_name = 'pages/rules.html'


def csrf_failure(request, reason=''):
    """Ошибка проверки CSRF-токена."""
    return render(request, 'pages/403csrf.html', status=403)


def page_not_found(request, exception):
    """Страница не найдена."""
    return render(request, 'pages/404.html', status=404)


def server_error(request):
    """Ошибка сервера."""
    return render(request, 'pages/500.html', status=500)
