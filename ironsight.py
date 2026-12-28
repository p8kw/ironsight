"""IronSight: small network checks for the command prompt."""

import argparse
import concurrent.futures
import ipaddress
import socket
import sys
import time

from colorama import Fore, Style, just_fix_windows_console

GOLD, RED, DIM, END = Fore.YELLOW, Fore.RED, Style.DIM, Style.RESET_ALL

BANNER = r"""
   ______________________________________________
  |  ____________________________________________|]
  | |  IRONSIGHT   = = = = = = = =              |
  |_|___________________________________________|
     \            ___________/
      \   ( )    /  |  /
       \        /___|_/
       |       |
       |       |
       |       |
       |_______|
"""

MENU = """
  [1] Scan common ports
  [2] Scan a port range
  [3] IP information
  [4] Connection time
  [5] New target
  [0] Exit
"""

PORTS = {
    21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS", 80: "HTTP", 110: "POP3", 111: "RPC",
    135: "Windows RPC", 139: "NetBIOS", 143: "IMAP", 389: "LDAP", 443: "HTTPS", 445: "SMB", 465: "SMTPS",
    587: "SMTP submission", 993: "IMAPS", 995: "POP3S", 1433: "SQL Server", 1521: "Oracle", 1723: "PPTP",
    1883: "MQTT", 2049: "NFS", 3000: "Web app", 3306: "MySQL", 3389: "Remote Desktop", 5000: "Web app",
    5432: "PostgreSQL", 5672: "RabbitMQ", 5900: "VNC", 5985: "WinRM", 6379: "Redis", 8000: "Web app",
    8080: "HTTP alternate", 8443: "HTTPS alternate", 9000: "Web app", 9200: "Elasticsearch",
    11211: "Memcached", 25565: "Minecraft", 27017: "MongoDB",
}
WORKERS = 100


def resolve(target: str) -> str:
    """Accepts an address or a host name and returns one IP address."""
    try:
        return str(ipaddress.ip_address(target))
    except ValueError:
        found = socket.getaddrinfo(target, None, type=socket.SOCK_STREAM)
        # Prefer IPv4, which more networks can reach.
        found.sort(key=lambda item: item[0] != socket.AF_INET)
        return found[0][4][0]


def connect(ip: str, port: int, timeout: float) -> float | None:
    """Returns the connection time in ms, or None when the port is not open."""
    start = time.perf_counter()
    try:
        with socket.create_connection((ip, port), timeout):
            return (time.perf_counter() - start) * 1000
    except OSError:
        return None


def scan(ip: str, ports: list[int], timeout: float) -> list[int]:
    found = []
    start = time.perf_counter()
    print(f"\n  Scanning {len(ports)} ports on {ip}\n")
    pool = concurrent.futures.ThreadPoolExecutor(WORKERS)
    jobs = {pool.submit(connect, ip, port, timeout): port for port in ports}
    try:
        for job in concurrent.futures.as_completed(jobs):
            if job.result() is not None:
                port = jobs[job]
                found.append(port)
                print(f"  {GOLD}open{END}  {port:<6} {PORTS.get(port, '')}")
    except KeyboardInterrupt:
        print("\n  Stopped")
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
    print(f"\n  {len(found)} open, {time.perf_counter() - start:.1f} seconds")
    if not found:
        print(f"  {DIM}A firewall can make open ports look closed.{END}")
    return sorted(found)


def information(target: str, ip: str) -> None:
    a = ipaddress.ip_address(ip)
    if a.is_loopback:
        kind = "This computer"
    elif a.is_link_local:
        kind = "Link-local"
    elif a.is_private:
        kind = "Private network"
    elif a.is_global:
        kind = "Public internet"
    else:
        kind = "Reserved"
    try:
        name = socket.gethostbyaddr(ip)[0]
    except OSError:
        name = "None"
    print(f"\n  Target        {target}\n  Address       {ip}\n  Version       IPv{a.version}\n  Type          {kind}\n  Reverse name  {name}")


def timing(ip: str, timeout: float) -> None:
    port = next((p for p in (443, 80, 22, 445, 53) if connect(ip, p, timeout) is not None), None)
    if port is None:
        print(f"\n  {RED}No common port answered, so there is nothing to time.{END}")
        return
    print(f"\n  Connecting to port {port} five times\n")
    times = []
    for i in range(1, 6):
        ms = connect(ip, port, timeout)
        print(f"  {i}  " + (f"{ms:.1f} ms" if ms is not None else f"{RED}no answer{END}"))
        if ms is not None:
            times.append(ms)
        time.sleep(0.3)
    if times:
        print(f"\n  Average {sum(times) / len(times):.1f} ms, {5 - len(times)} of 5 lost")


def parse_ports(text: str) -> list[int]:
    ports = set()
    for part in text.replace(" ", "").split(","):
        first, _, last = part.partition("-")
        low, high = int(first), int(last or first)
        if not 1 <= low <= high <= 65535:
            raise ValueError("Ports go from 1 to 65535")
        ports.update(range(low, high + 1))
    return sorted(ports)


def ask_target() -> tuple[str, str]:
    while True:
        target = input(f"  {GOLD}Target IP : {END}").strip()
        if not target:
            continue
        try:
            return target, resolve(target)
        except (OSError, UnicodeError):
            print(f"  {RED}That address or name was not found.{END}")


def interactive(timeout: float) -> None:
    print(GOLD + BANNER + END)
    print(f"  {DIM}Only scan systems you own or have permission to test.{END}\n")
    target, ip = ask_target()
    while True:
        print(MENU)
        choice = input(f"  {GOLD}Select : {END}").strip()
        if choice == "1":
            scan(ip, sorted(PORTS), timeout)
        elif choice == "2":
            try:
                ports = parse_ports(input("  Ports (example 1-1024 or 80,443) : "))
            except ValueError as error:
                print(f"  {RED}{error}{END}")
                continue
            scan(ip, ports, timeout)
        elif choice == "3":
            information(target, ip)
        elif choice == "4":
            timing(ip, timeout)
        elif choice == "5":
            target, ip = ask_target()
        elif choice == "0":
            return


def main() -> int:
    just_fix_windows_console()
    p = argparse.ArgumentParser("ironsight", description="Port scan and IP checks for systems you are allowed to test.")
    p.add_argument("target", nargs="?", help="address or host name; leave out for the menu")
    p.add_argument("-p", "--ports", help="for example 1-1024 or 80,443")
    p.add_argument("-t", "--timeout", type=float, default=1.0, help="seconds to wait for each port (default 1)")
    a = p.parse_args()
    if not 0.05 <= a.timeout <= 30:
        p.error("the timeout must be between 0.05 and 30 seconds")
    try:
        if a.target is None:
            interactive(a.timeout)
            return 0
        ports = parse_ports(a.ports) if a.ports else sorted(PORTS)
        scan(resolve(a.target), ports, a.timeout)
        return 0
    except ValueError as error:
        print(f"  {RED}{error}{END}", file=sys.stderr)
    except OSError:
        print(f"  {RED}That address or name was not found.{END}", file=sys.stderr)
    except (KeyboardInterrupt, EOFError):
        print()
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
