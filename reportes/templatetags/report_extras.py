from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)

@register.filter
def replace(value, arg):
    """Reemplaza caracteres en un string (ej: _ por espacio)"""
    return value.replace(arg, ' ')
