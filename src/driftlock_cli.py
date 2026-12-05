import json
import os
import httpx
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from src.target_inspector import process_website
from src.report_generator import write_report

console = Console()
OLLAMA_CHAT_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = os.getenv("DRIFTLOCK_OLLAMA_MODEL", "llama3.2:3b")

def ask_ollama_about_report(report_md: str, report_json: dict, question: str) -> str:
    system_msg = (
        "You are DRIFTLOCK's explainability assistant. Answer strictly from the provided "
        "investigation report and JSON data. Explain observed headers, response time, SHA-256 "
        "snapshot hash, and the five DRIFTLOCK layers (IBSM, PIASL, QQFSV, SLEE, CARS) clearly. "
        "Never invent numbers or live security claims not present in the report."
    )
    user_msg = (
        f"MARKDOWN REPORT:\n{report_md}\n\n"
        f"JSON DATA:\n{json.dumps(report_json, indent=2)}\n\n"
        f"USER QUESTION:\n{question}"
    )
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg},
        ],
        "stream": False,
    }
    try:
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(OLLAMA_CHAT_URL, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data.get("message", {}).get("content", "").strip() or "Empty response from Ollama."
    except Exception as exc:
        return (
            f"Could not reach Ollama at {OLLAMA_CHAT_URL} using model '{OLLAMA_MODEL}'. "
            f"Start Ollama ('ollama serve') and pull the model ('ollama pull {OLLAMA_MODEL}'). "
            f"Details: {exc}"
        )

def show_banner():
    console.print(
        Panel(
            "[bold bright_green]DRIFTLOCK[/bold bright_green]\n"
            "[dim #a3e635]Customized SOC Overlay & Explainable Telemetry CLI[/dim #a3e635]",
            border_style="bright_green",
            padding=(1, 2),
        )
    )

def show_menu(url: str | None, has_result: bool, has_report: bool):
    tbl = Table(border_style="green", header_style="bold #a3e635")
    tbl.add_column("Opt", style="bold bright_green", width=5)
    tbl.add_column("Action", style="white")
    tbl.add_column("Status", style="dim")
    tbl.add_row("<A>", "PASTE YOUR WEBSITE LINK", url or "Pending")
    tbl.add_row("<B>", "START PROCESSING YOUR WEBSITE", "Ready" if url else "Set <A> first")
    tbl.add_row("<C>", "GENERATE THE REPORT", "Ready" if has_result else "Run <B> first")
    tbl.add_row("<D>", "ASK QUERY ABOUT THE REPORT (OLLAMA)", f"Ready ({OLLAMA_MODEL})" if has_report else "Run <C> first")
    tbl.add_row("<Q>", "QUIT", "Exit")
    console.print(tbl)

def main():
    url = None
    result = None
    last_md_path = None
    last_md_text = None

    while True:
        os.system("cls" if os.name == "nt" else "clear")
        show_banner()
        show_menu(url, result is not None, last_md_text is not None)
        default_opt = "A" if not url else ("B" if not result else ("C" if not last_md_text else "D"))
        choice = Prompt.ask(
            "[bold bright_green]Choose[/bold bright_green]",
            choices=["A", "B", "C", "D", "Q"],
            default=default_opt,
            case_sensitive=False,
        ).upper()

        if choice == "A":
            raw = Prompt.ask("[bold #a3e635]Paste website link[/bold #a3e635]")
            try:
                from src.target_inspector import normalize_url
                url = normalize_url(raw)
                result = None
                last_md_path = None
                last_md_text = None
                console.print(f"[bright_green]Saved:[/bright_green] {url}")
            except ValueError as e:
                console.print(f"[bold red]Invalid URL:[/bold red] {e}")
            Prompt.ask("\n[dim]Press Enter[/dim]", default="")

        elif choice == "B":
            if not url:
                console.print("[bold yellow]Select <A> first.[/bold yellow]")
            else:
                with console.status("[bold bright_green]Running DRIFTLOCK 5-layer checks...[/bold bright_green]"):
                    result = process_website(url)
                console.print(f"[bright_green]Done.[/bright_green] Status={result['status_code']} | Latency={result['latency_ms']} ms")
            Prompt.ask("\n[dim]Press Enter[/dim]", default="")

        elif choice == "C":
            if not result:
                console.print("[bold yellow]Run <B> first.[/bold yellow]")
            else:
                custom_dir = Prompt.ask(
                    "[bold #a3e635]Save folder (Enter for default 'reports')[/bold #a3e635]",
                    default="reports",
                )
                md_file, json_file = write_report(result, out_dir=custom_dir)
                last_md_path = md_file
                with open(md_file, "r", encoding="utf-8") as f:
                    last_md_text = f.read()
                console.print(f"[bright_green]Created:[/bright_green] {md_file}\n[bright_green]Created:[/bright_green] {json_file}")
            Prompt.ask("\n[dim]Press Enter[/dim]", default="")

        elif choice == "D":
            if not last_md_text or not result:
                console.print("[bold yellow]Run <C> first so a report exists to query.[/bold yellow]")
            else:
                console.print(f"[dim]Querying report: {last_md_path} (type 'exit' to return)[/dim]")
                while True:
                    q = Prompt.ask("[bold #a3e635]Ask about the report[/bold #a3e635]")
                    if q.strip().lower() in ("exit", "quit", "back"):
                        break
                    with console.status("[bold bright_green]Ollama is explaining the report...[/bold bright_green]"):
                        ans = ask_ollama_about_report(last_md_text, result, q)
                    console.print(Panel(ans, title="DRIFTLOCK Explainability (<D>)", border_style="green"))
            Prompt.ask("\n[dim]Press Enter[/dim]", default="")

        elif choice == "Q":
            break

if __name__ == "__main__":
    main()
