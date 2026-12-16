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
