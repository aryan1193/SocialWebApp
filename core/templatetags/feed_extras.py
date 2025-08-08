from django import template
import re
register = template.Library()

@register.filter
def get_item(dictionary, key):
    return dictionary.get(key, [])

@register.filter
def highlight_mentions(text):
    return re.sub(r'@(\w+)', r'<span class="text-primary">@\1</span>', text)
highlight_mentions.is_safe = True