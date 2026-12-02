import base64
import hashlib
from html.parser import HTMLParser

import pytest

from backend import agents, demo
from backend.demo_interaction import SCRIPT
from backend.models import AgentProfile, Employee


class Scripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.script = False
        self.bodies = []
        self.events = []

    def handle_starttag(self, tag, attrs):
        self.events += [key for key, _ in attrs if key.startswith('on') or key in {'src', 'srcset'}]
        if tag == 'script':
            self.script = True
            self.bodies.append('')

    def handle_data(self, data):
        if self.script:
            self.bodies[-1] += data

    def handle_endtag(self, tag):
        if tag == 'script':
            self.script = False


@pytest.mark.parametrize('template', list(demo.TEMPLATES))
def test_demos_only_execute_fixed_hash_pinned_script(template):
    html = demo.render_demo('</script><script>alert(1)</script>', '"><img src=x onerror=alert(2)>', template)
    parsed = Scripts()
    parsed.feed(html)
    assert parsed.bodies == [SCRIPT] and parsed.events == []
    digest = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
    assert f"script-src 'sha256-{digest}'" in demo.demo_csp()
    assert "sandbox allow-scripts;" in demo.demo_csp()
    assert 'allow-same-origin' not in demo.demo_csp()
    assert "connect-src 'none'" in demo.demo_csp() and "form-action 'none'" in demo.demo_csp()
    assert '<img ' not in html and '<script>alert' not in html
    assert 'Gerçek randevu veya WhatsApp mesajı oluşturulmaz' in html
    assert len(html) < 60_000


def test_quality_contract_applies_to_existing_expert_profiles_without_overwriting_patron_settings():
    profile = AgentProfile(employee_id=7, company_id=1, system_prompt='Patronun mevcut özel talimatı')
    original = profile.system_prompt
    for role in ('Full Stack Developer', 'UI/UX Designer', 'QA ve güvenlik uzmanı'):
        prompt = agents.effective_system_prompt(profile, Employee(role=role))
        assert prompt.startswith(original) and agents.SOFTWARE_QUALITY in prompt
        assert '360, 768 ve 1440' in prompt and 'gerçek gönderim kapalı' in prompt
    assert agents.effective_system_prompt(profile, Employee(role='Satış temsilcisi')) == original
    assert profile.system_prompt == original
