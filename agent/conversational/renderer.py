"""Response rendering with templates."""
from typing import Any, Dict, Optional
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape


# Initialize Jinja2 environment
template_dir = Path(__file__).parent / "templates"
if not template_dir.exists():
    template_dir.mkdir(parents=True)

env = Environment(
    loader=FileSystemLoader(template_dir),
    autoescape=select_autoescape()
)


# Default templates if not found on disk
DEFAULT_TEMPLATES = {
    "product_info.md.j2": """
# {{ product.name }}

{% if product.annual_fee %}
**Annual Fee:** ${{ product.annual_fee }}
{% endif %}

{% if product.rewards %}
## Rewards
{% for reward in product.rewards %}
- {{ reward }}
{% endfor %}
{% endif %}

{% if product.features %}
## Key Features
{% for feature in product.features %}
- {{ feature }}
{% endfor %}
{% endif %}

{% if product.opening_bonus %}
## Welcome Bonus
{{ product.opening_bonus }}
{% endif %}
""",

    "comparison.md.j2": """
# Product Comparison

| Feature | {% for p in products %}{{ p.name }} | {% endfor %}
|---------|{% for p in products %}-------------|{% endfor %}
| Annual Fee | {% for p in products %}${{ p.annual_fee }} | {% endfor %}
{% if products[0].rewards %}| Rewards | {% for p in products %}{% if p.rewards %}{{ p.rewards[0] }}{% endif %} | {% endfor %}{% endif %}
{% if products[0].features %}| Key Feature | {% for p in products %}{% if p.features %}{{ p.features[0] }}{% endif %} | {% endfor %}{% endif %}

## Key Differences
{% for p in products %}
### {{ p.name }}
- Annual fee: ${{ p.annual_fee }}
{% if p.rewards %}- Top reward: {{ p.rewards[0] }}{% endif %}
{% if p.features %}- Notable feature: {{ p.features[0] }}{% endif %}
{% endfor %}
""",

    "error.md.j2": """
Error: {{ message }}

Please try again or rephrase your query.""",
}


def _ensure_templates():
    """Create default templates if they don't exist."""
    for name, content in DEFAULT_TEMPLATES.items():
        template_path = template_dir / name
        if not template_path.exists():
            template_path.write_text(content)


def render_response(intent: str, data: Dict[str, Any], format: str = "markdown") -> str:
    """Render a response using templates.
    
    Args:
        intent: The classified intent (cost, benefits, etc)
        data: Data to render in the template
        format: Output format (currently only markdown supported)
    
    Returns:
        Rendered response string
    """
    _ensure_templates()
    
    if intent == "comparison":
        template = env.get_template("comparison.md.j2")
        return template.render(**data)
    
    # Default to product info template
    template = env.get_template("product_info.md.j2")
    return template.render(product=data)


def render_error(message: str, format: str = "markdown") -> str:
    """Render an error message.
    
    Args:
        message: The error message
        format: Output format
    
    Returns:
        Formatted error string
    """
    _ensure_templates()
    template = env.get_template("error.md.j2")
    return template.render(message=message)