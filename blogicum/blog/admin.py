from django.contrib import admin
from django.contrib.auth.models import Group
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils import timezone

from .models import Category, Comment, Location, Post, User

admin.site.unregister(User)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_per_page = 10
    list_display = ('id', 'username', 'email', 'first_name',
                    'last_name', 'posts_count')
    search_fields = ('username', 'email')
    list_filter = ('username', 'email')
    list_display_links = ('username', 'id')
    fieldsets = (
        (None, {'fields': ('username', 'email', 'password')}),
        ('Личная информация', {'fields': ('first_name', 'last_name')})
    )
    actions = ['make_active', 'make_inactive']

    @admin.display(description='Постов у пользователя')
    def posts_count(self, obj):
        return obj.posts.count()

    @admin.action(description='Активировать выбранных')
    def make_active(self, request, queryset):
        queryset.update(is_active=True)

    @admin.action(description='Деактивировать выбранных')
    def make_inactive(self, request, queryset):
        queryset.update(is_active=False)


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_per_page = 10
    search_fields = ('title', 'text')
    list_select_related = ('author', 'category', 'location')
    save_on_top = True
    autocomplete_fields = ('author', 'category', 'location')

    list_display = (
        'id', 'title', 'author', 'short_text', 'category',
        'pub_date', 'location', 'is_published', 'is_draft', 'created_at',
    )
    list_display_links = ('title',)
    list_editable = ('category', 'is_published', 'location')
    readonly_fields = ('is_draft',)
    list_filter = ('category', 'location', 'is_published', 'created_at')
    empty_value_display = '-пусто-'
    actions = ['make_hidden', 'make_published']

    def get_changeform_initial_data(self, request):
        """При создании поста сразу подставляем автора и текущую дату."""
        return {
            'author': request.user.pk,
            'pub_date': timezone.now(),
        }

    def get_readonly_fields(self, request, obj=None):
        """У черновика нельзя менять флаг is_published вручную."""
        readonly = super().get_readonly_fields(request, obj)
        if obj and obj.is_draft:
            readonly = tuple(readonly) + ('is_published',)
        return readonly

    @admin.display(description='Текст')
    def short_text(self, obj):
        """Первые 30 символов текста вместо огромного поля."""
        if len(obj.text) > 30:
            return obj.text[:30] + '…'
        return obj.text

    @admin.action(description='Скрыть выбранные публикации')
    def make_hidden(self, request, queryset):
        updated = queryset.filter(is_draft=False).update(is_published=False)
        skipped = queryset.filter(is_draft=True).count()
        msg = f'Скрыто публикаций: {updated}.'
        if skipped:
            msg += f' Пропущено черновиков: {skipped}.'
        self.message_user(request, msg)

    @admin.action(description='Опубликовать выбранные публикации')
    def make_published(self, request, queryset):
        updated = queryset.filter(is_draft=False).update(is_published=True)
        skipped = queryset.filter(is_draft=True).count()
        msg = f'Опубликовано публикаций: {updated}.'
        if skipped:
            msg += f' Пропущено черновиков: {skipped}.'
        self.message_user(request, msg)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_per_page = 10
    search_fields = ('title', )
    list_display = ('pk', 'title', 'description', 'slug',
                    'is_published', 'created_at')
    list_editable = ('slug', 'is_published')
    list_filter = ('created_at', )
    empty_value_display = '-пусто-'
    actions = ['make_hidden', 'make_published']

    @admin.action(description='Скрыть выбранные категории')
    def make_hidden(self, request, queryset):
        queryset.update(is_published=False)

    @admin.action(description='Опубликовать выбранные категории')
    def make_published(self, request, queryset):
        queryset.update(is_published=True)


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_per_page = 10
    search_fields = ('name', )
    list_display = ('pk', 'name', 'is_published', 'created_at')
    list_editable = ('is_published', )
    list_filter = ('created_at', )
    empty_value_display = '-пусто-'
    actions = ['make_hidden', 'make_published']

    @admin.action(description='Скрыть выбранные местоположения')
    def make_hidden(self, request, queryset):
        queryset.update(is_published=False)

    @admin.action(description='Опубликовать выбранные местоположения')
    def make_published(self, request, queryset):
        queryset.update(is_published=True)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_per_page = 10
    search_fields = ('text', )
    list_display = ('id', 'text', 'author', 'post', 'created_at')
    list_display_links = ('text', )
    list_filter = ('created_at', )


admin.site.unregister(Group)