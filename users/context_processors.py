from django.conf import settings


def theme(request):
    """Добавляет в контекст тему оформления пользователя для подключения нужного CSS."""
    theme_name = 'light'
    if request.user.is_authenticated:
        theme_name = getattr(request.user, 'theme', 'light') or 'light'
        if theme_name not in ('light', 'dark'):
            theme_name = 'light'
    return {
        'theme': theme_name,
        'theme_css': f'css/{theme_name}_theme.css',
    }
