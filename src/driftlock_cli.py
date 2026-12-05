import os
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

from src.target_inspector import process_website
from src.report_generator import write_report

console = Console()


def show_banner():
    console.print(
        Panel(
            "[bold bright_green]DRIFTLOCK[/bold bright_green]\n"
            "[dim #a3e635]Customized SOC Overlay & Telemetry CLI[/dim #a3e635]",
            border_style="bright_green",
            padding=(1, 2),
        )
    )


def show_menu(url: str | None, has_result: bool):
    tbl = Table(border_style="green", header_style="bold #a3e635")
    tbl.add_column("Opt", style="bold bright_green", width=5)
    tbl.add_column("Action", style="white")
    tbl.add_column("Status", style="dim")
    tbl.add_row("<A>", "PASTE YOUR WEBSITE LINK", url or "Pending")
    tbl.add_row("<B>", "START PROCESSING YOUR WEBSITE", "Ready" if url else "Set <A> first")
    tbl.add_row("<C>", "GENERATE THE REPORT", "Ready" if has_result else "Run <B> first")
    tbl.add_row("<Q>", "QUIT", "Exit")
    console.print(tbl)


def main():
    url = None
    result = None

    while True:
        os.system("cls" if os.name == "nt" else "clear")
        show_banner()
        show_menu(url, result is not None)
        default_opt = "A" if not url else ("B" if not result else "C")
        choice = Prompt.ask(
            "[bold bright_green]Choose[/bold bright_green]",
            choices=["A", "B", "C", "Q"],
            default=default_opt,
            case_sensitive=False,
        ).upper()

        if choice == "A":
            raw = Prompt.ask("[bold #a3e635]Paste website link[/bold #a3e635]")
            try:
                from src.target_inspector import normalize_url
                url = normalize_url(raw)
                result = None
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
                console.print(
                    f"[bright_green]Done.[/bright_green] Status={result['status_code']} | Latency={result['latency_ms']} ms"
                )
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
                console.print(f"[bright_green]Created:[/bright_green] {md_file}\n[bright_green]Created:[/bright_green] {json_file}")
            Prompt.ask("\n[dim]Press Enter[/dim]", default="")

        elif choice == "Q":
            break


if __name__ == "__main__":
    main()
