from django import template

register = template.Library()

@register.filter
def add_class(value, css_class):
    if hasattr(value, 'as_widget'):
        return value.as_widget(attrs={'class': css_class})
    return value

@register.filter
def add_placeholder(value, placeholder):
    if hasattr(value, 'as_widget') and hasattr(value, 'field'):
        attrs = value.field.widget.attrs.copy()
        attrs['placeholder'] = placeholder
        return value.as_widget(attrs=attrs)
    return value

@register.filter
def add_attr(value, attr_string):
    if hasattr(value, 'as_widget') and hasattr(value, 'field'):
        attrs = value.field.widget.attrs.copy()
        if '=' in attr_string:
            key, value_attr = attr_string.split('=', 1)
            attrs[key] = value_attr
        return value.as_widget(attrs=attrs)
    return value
