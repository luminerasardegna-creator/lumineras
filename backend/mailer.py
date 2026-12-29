"""Service emails (password reset) sent through Brevo's HTTP API.

Needs BREVO_API_KEY and MAIL_FROM (a sender address verified on Brevo).
Without them the "forgot password" link stays hidden in the app.
"""
import html
import os

import httpx

BREVO_API_KEY = os.environ.get("BREVO_API_KEY", "").strip()
MAIL_FROM = os.environ.get("MAIL_FROM", "").strip()
MAIL_ENABLED = bool(BREVO_API_KEY and MAIL_FROM)

_RESET = {
    "it": ("Reimposta la tua password di LUMI", "Hai chiesto di reimpostare la password di LUMI. Tocca il pulsante per sceglierne una nuova.",
           "Scegli una nuova password", "Il link vale 30 minuti e si può usare una volta sola. Se non l'hai chiesto tu, ignora questa email: la tua password non cambia."),
    "en": ("Reset your LUMI password", "You asked to reset your LUMI password. Tap the button to choose a new one.",
           "Choose a new password", "The link is valid for 30 minutes and can be used only once. If you did not ask for this, ignore this email: your password will not change."),
    "de": ("Setze dein LUMI-Passwort zurück", "Du möchtest dein LUMI-Passwort zurücksetzen. Tippe auf den Button, um ein neues zu wählen.",
           "Neues Passwort wählen", "Der Link ist 30 Minuten gültig und nur einmal verwendbar. Falls du das nicht warst, ignoriere diese E-Mail: Dein Passwort bleibt unverändert."),
    "fr": ("Réinitialise ton mot de passe LUMI", "Tu as demandé à réinitialiser ton mot de passe LUMI. Touche le bouton pour en choisir un nouveau.",
           "Choisir un nouveau mot de passe", "Le lien est valable 30 minutes et ne peut être utilisé qu'une fois. Si tu n'as rien demandé, ignore cet e-mail : ton mot de passe ne change pas."),
    "es": ("Restablece tu contraseña de LUMI", "Has pedido restablecer tu contraseña de LUMI. Toca el botón para elegir una nueva.",
           "Elegir una nueva contraseña", "El enlace es válido durante 30 minutos y solo se puede usar una vez. Si no lo has pedido tú, ignora este correo: tu contraseña no cambia."),
}


def reset_email(lang: str, link: str) -> tuple:
    """Subject, plain text and HTML of the reset email."""
    subject, intro, button, note = _RESET.get(lang) or _RESET["it"]
    text = f"{intro}\n\n{link}\n\n{note}\n\nLUMI"
    body = (
        '<div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;padding:24px;color:#2E4D40">'
        f'<h2 style="color:#629983">LUMI</h2><p>{html.escape(intro)}</p>'
        f'<p style="margin:28px 0"><a href="{html.escape(link, quote=True)}" style="background:#629983;color:#fff;padding:14px 24px;'
        f'border-radius:999px;text-decoration:none;font-weight:bold">{html.escape(button)}</a></p>'
        f'<p style="font-size:13px;color:#4A4A46">{html.escape(note)}</p></div>'
    )
    return subject, text, body


async def send_reset_email(to: str, lang: str, link: str) -> None:
    subject, text, body = reset_email(lang, link)
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={"api-key": BREVO_API_KEY, "Content-Type": "application/json"},
            json={"sender": {"name": "LUMI", "email": MAIL_FROM}, "to": [{"email": to}],
                  "subject": subject, "textContent": text, "htmlContent": body},
        )
    if resp.status_code >= 300:
        raise RuntimeError(f"Brevo HTTP {resp.status_code}: {resp.text[:200]}")


_MESA = {
    "it": ("Sei al tavolo: {name}", "Ciao {user}, il tuo posto a Sa Mesa è confermato.", "Apri il tavolo",
           "Ristorante", "Quando", "Indirizzo", "Se non puoi più venire, apri il tavolo nell'app e tocca «Abbandona»."),
    "en": ("You're at the table: {name}", "Hi {user}, your seat at Sa Mesa is confirmed.", "Open the table",
           "Restaurant", "When", "Address", "If you can no longer come, open the table in the app and tap “Leave”."),
}
_MONTHS_IT = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
              "settembre", "ottobre", "novembre", "dicembre"]


def _when_text(iso: str, lang: str) -> str:
    from datetime import datetime
    from zoneinfo import ZoneInfo
    try:
        d = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/Rome"))
    except Exception:
        return iso
    if lang == "it":
        return f"{d.day} {_MONTHS_IT[d.month - 1]} {d.year}, ore {d:%H:%M}"
    return d.strftime("%d %B %Y, %H:%M")


def mesa_email(lang: str, user_name: str, mesa: dict, link: str) -> tuple:
    lang = lang if lang in _MESA else ("it" if lang not in ("en", "de", "fr", "es") else "en")
    subj, intro, button, l_rest, l_when, l_addr, note = _MESA[lang]
    name = mesa.get("restaurant_name", "")
    when = _when_text(mesa.get("datetime", ""), lang)
    addr = mesa.get("restaurant_address") or ""
    subject = subj.format(name=name)
    intro = intro.format(user=user_name or "")
    rows = [(l_rest, name), (l_when, when)] + ([(l_addr, addr)] if addr else [])
    text = intro + "\n\n" + "\n".join(f"{k}: {v}" for k, v in rows) + f"\n\n{link}\n\n{note}\n\nLUMI"
    table = "".join(f'<tr><td style="padding:4px 12px 4px 0;color:#4A4A46">{html.escape(k)}</td>'
                    f'<td style="padding:4px 0"><b>{html.escape(v)}</b></td></tr>' for k, v in rows)
    body = (
        '<div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;padding:24px;color:#2E4D40">'
        f'<h2 style="color:#7A2812">LUMI · Sa Mesa</h2><p>{html.escape(intro)}</p><table>{table}</table>'
        f'<p style="margin:28px 0"><a href="{html.escape(link, quote=True)}" style="background:#629983;color:#fff;padding:14px 24px;'
        f'border-radius:999px;text-decoration:none;font-weight:bold">{html.escape(button)}</a></p>'
        f'<p style="font-size:13px;color:#4A4A46">{html.escape(note)}</p></div>'
    )
    return subject, text, body


async def _send(to: str, subject: str, text: str, body: str) -> None:
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={"api-key": BREVO_API_KEY, "Content-Type": "application/json"},
            json={"sender": {"name": "LUMI", "email": MAIL_FROM}, "to": [{"email": to}],
                  "subject": subject, "textContent": text, "htmlContent": body},
        )
    if resp.status_code >= 300:
        raise RuntimeError(f"Brevo HTTP {resp.status_code}: {resp.text[:200]}")


async def send_mesa_email(to: str, lang: str, user_name: str, mesa: dict, link: str) -> None:
    """Seat confirmation for Sa Mesa. Does nothing until Brevo is configured."""
    if not (MAIL_ENABLED and to):
        return
    await _send(to, *mesa_email(lang, user_name, mesa, link))


async def send_lead_email(to: str, lead: dict, plan: str, link: str) -> None:
    """A company left its contact on the "Per le aziende" page. Does nothing until Brevo is configured."""
    if not (MAIL_ENABLED and to):
        return
    rows = [("Azienda", lead["company_name"]), ("Referente", lead["contact_name"]), ("Email", lead["email"]),
            ("Telefono", lead["phone"]), ("Interesse", plan), ("Messaggio", lead["message"])]
    rows = [(k, v) for k, v in rows if v]
    text = "\n".join(f"{k}: {v}" for k, v in rows) + f"\n\n{link}\n\nLUMI"
    body = ('<div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;padding:24px;color:#2E4D40">'
            '<h2 style="color:#629983">LUMI</h2>'
            + "".join(f"<p><b>{html.escape(k)}:</b> {html.escape(v)}</p>" for k, v in rows)
            + f'<p><a href="{html.escape(link, quote=True)}">Apri le richieste</a></p></div>')
    await _send(to, f"Nuova richiesta da {' '.join(lead['company_name'].split())}", text, body)
