from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import (
    CreateView, DeleteView, DetailView, ListView, UpdateView,
)

from core.constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post

User = get_user_model()


def get_posts():
    """Все посты со связанными объектами и числом комментариев."""
    return Post.objects.select_related(
        'author', 'category', 'location'
    ).annotate(
        comment_count=Count('comments')
    ).order_by(*Post._meta.ordering)


def filter_published(posts):
    """Оставляет только посты, доступные всем посетителям."""
    return posts.filter(
        is_published=True,
        is_draft=False,
        category__is_published=True,
        pub_date__lte=timezone.now(),
    )


def get_visible_post(user, post_id):
    """Пост по id: автору доступен всегда, остальным — если опубликован."""
    post = get_object_or_404(get_posts(), pk=post_id)
    if post.author != user:
        post = get_object_or_404(filter_published(get_posts()), pk=post_id)
    return post


class IndexListView(ListView):
    """Главная страница."""

    template_name = 'blog/index.html'
    paginate_by = POSTS_BY_PAGE

    def get_queryset(self):
        return filter_published(get_posts())


class CategoryPostsListView(ListView):
    """Страница категории."""

    template_name = 'blog/category.html'
    paginate_by = POSTS_BY_PAGE

    def get_category(self):
        return get_object_or_404(
            Category,
            slug=self.kwargs['category_slug'],
            is_published=True,
        )

    def get_queryset(self):
        self.category = self.get_category()
        return filter_published(get_posts()).filter(category=self.category)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category'] = self.category
        return context


class ProfileListView(ListView):
    """Страница пользователя с его публикациями."""

    template_name = 'blog/profile.html'
    paginate_by = POSTS_BY_PAGE

    def get_queryset(self):
        self.author = get_object_or_404(
            User, username=self.kwargs['username']
        )
        posts = get_posts().filter(author=self.author)
        # Автор видит все свои посты, остальные — только опубликованные.
        if self.request.user != self.author:
            posts = filter_published(posts)
        return posts

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['profile'] = self.author
        return context


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование своего профиля."""

    form_class = ProfileForm
    template_name = 'blog/user.html'
    context_object_name = 'profile'

    def get_object(self, queryset=None):
        return get_object_or_404(User, pk=self.request.user.pk)

    def get_success_url(self):
        return reverse('blog:profile', args=(self.object.username,))


class RegistrationView(CreateView):
    """Регистрация нового пользователя."""

    form_class = UserCreationForm
    template_name = 'registration/registration_form.html'
    success_url = reverse_lazy('login')


class PostDetailView(DetailView):
    """Страница публикации с комментариями."""

    template_name = 'blog/detail.html'

    def get_object(self, queryset=None):
        return get_visible_post(self.request.user, self.kwargs['post_id'])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = CommentForm()
        context['comments'] = self.object.comments.select_related('author')
        return context


class PostCreateView(LoginRequiredMixin, CreateView):
    """Создание публикации."""

    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('blog:profile', args=(self.request.user.username,))


class PostAuthorMixin(LoginRequiredMixin):
    """Изменять и удалять пост может только его автор."""

    model = Post
    template_name = 'blog/create.html'
    pk_url_kwarg = 'post_id'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        post = get_object_or_404(Post, pk=kwargs['post_id'])
        if post.author != request.user:
            return redirect('blog:post_detail', post_id=post.pk)
        return super().dispatch(request, *args, **kwargs)


class PostUpdateView(PostAuthorMixin, UpdateView):
    """Редактирование публикации."""

    form_class = PostForm

    def get_success_url(self):
        return reverse('blog:post_detail', args=(self.object.pk,))


class PostDeleteView(PostAuthorMixin, DeleteView):
    """Удаление публикации."""

    success_url = reverse_lazy('blog:index')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = PostForm(instance=self.object)
        return context


@login_required
def add_comment(request, post_id):
    """Добавление комментария."""
    post = get_visible_post(request.user, post_id)
    form = CommentForm(request.POST or None)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
    return redirect('blog:post_detail', post_id=post_id)


class CommentAuthorMixin(LoginRequiredMixin):
    """Изменять и удалять комментарий может только его автор."""

    model = Comment
    template_name = 'blog/comment.html'
    pk_url_kwarg = 'comment_id'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        comment = get_object_or_404(
            Comment, pk=kwargs['comment_id'], post_id=kwargs['post_id']
        )
        if comment.author != request.user:
            return redirect('blog:post_detail', post_id=kwargs['post_id'])
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        return reverse('blog:post_detail', args=(self.kwargs['post_id'],))


class CommentUpdateView(CommentAuthorMixin, UpdateView):
    """Редактирование комментария."""

    form_class = CommentForm


class CommentDeleteView(CommentAuthorMixin, DeleteView):
    """Удаление комментария."""


@login_required
@require_POST
def publish_post(request, post_id):
    """Автор публикует свой черновик. Скрытый админом обычный пост — нельзя."""
    post = get_object_or_404(Post, pk=post_id)

    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post.pk)

    # Черновик публикует сам автор: снимаем is_draft и гарантируем is_published.
    if post.is_draft:
        post.is_draft = False
        post.is_published = True
        post.save(update_fields=['is_draft', 'is_published'])
        return redirect('blog:post_detail', post_id=post.pk)

    # Обычный пост, скрытый администратором, автор публиковать не может.
    if not post.is_published:
        messages.warning(
            request,
            'Пост скрыт администрацией и не может быть опубликован вами.'
        )

    return redirect('blog:post_detail', post_id=post.pk)