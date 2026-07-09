"""CLI interactivo para probar el agente en terminal — perfecto para grabar video demo.

Uso:
    python scripts/demo_cli.py --tenant demo --phone 5215559998888 --name "Carlos"

Comandos especiales en el chat:
    /salir      — termina
    /reset      — nueva conversación
    /status     — muestra estado de la conversación
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

from app.agent.engine import run_turn
from app.db.models import Conversation, Tenant
from app.db.session import SessionLocal

console = Console()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tenant", default="demo")
    parser.add_argument("--phone", default="5215559998888")
    parser.add_argument("--name", default=None)
    args = parser.parse_args()

    db = SessionLocal()
    try:
        tenant = db.query(Tenant).filter(Tenant.slug == args.tenant).one_or_none()
        if tenant is None:
            console.print(f"[red]Tenant '{args.tenant}' no existe. Corre init_db + seed primero.[/]")
            raise SystemExit(1)

        console.print(
            Panel.fit(
                f"Demo CLI de [bold cyan]{tenant.name}[/]\n"
                f"Cliente simulado: {args.name or 'Anónimo'} ({args.phone})\n"
                f"Escribe tu mensaje. Comandos: /salir /reset /status",
                title="autoventas-ia",
                border_style="cyan",
            )
        )

        while True:
            try:
                msg = Prompt.ask("[bold green]tú[/]")
            except (EOFError, KeyboardInterrupt):
                console.print("\n[yellow]Hasta luego.[/]")
                break

            if msg.strip() == "/salir":
                break
            if msg.strip() == "/reset":
                conv = (
                    db.query(Conversation)
                    .filter(Conversation.tenant_id == tenant.id, Conversation.customer_phone == args.phone)
                    .order_by(Conversation.created_at.desc())
                    .first()
                )
                if conv:
                    conv.status = "closed"
                    db.commit()
                console.print("[yellow]Conversación reiniciada.[/]")
                continue
            if msg.strip() == "/status":
                conv = (
                    db.query(Conversation)
                    .filter(Conversation.tenant_id == tenant.id, Conversation.customer_phone == args.phone)
                    .order_by(Conversation.created_at.desc())
                    .first()
                )
                if conv:
                    console.print(
                        f"[cyan]conv={conv.id} status={conv.status} qualified={conv.qualified} msgs={len(conv.messages)}[/]"
                    )
                else:
                    console.print("[cyan]Sin conversación activa[/]")
                continue
            if not msg.strip():
                continue

            try:
                reply = run_turn(db, args.tenant, args.phone, msg, customer_name=args.name)
            except Exception as e:
                console.print(f"[red]Error: {e}[/]")
                continue

            console.print(Panel(reply, title="[bold magenta]Ana · Acme Motors[/]", border_style="magenta"))

    finally:
        db.close()


if __name__ == "__main__":
    main()
