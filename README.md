# IronSight

Port scanning and basic IP checks from the Windows command prompt. Start it, type a target, pick a check.

```
   ______________________________________________
  |  ____________________________________________|]
  | |  IRONSIGHT   = = = = = = = =              |
  |_|___________________________________________|
     \            ___________/
      \   ( )    /  |  /
       \        /___|_/
       |       |
       |       |
       |_______|

  Target IP :
```

Only scan systems you own or have written permission to test.

## Start

1. Install [Python 3.10 or newer](https://www.python.org/downloads/).
2. Download this repository and open `start.bat`.

The first start creates a private `.venv` folder and installs the one library it needs, colorama. Then it asks for the target.

## Checks

| Option | What it does |
| --- | --- |
| Scan common ports | Tries 40 well-known TCP ports and names the usual service |
| Scan a port range | Takes ranges and lists, such as `1-1024` or `80,443` |
| IP information | Address type, version and reverse name |
| Connection time | Times five TCP connections to a port that answers |

It also runs without the menu:

```
start.bat 192.0.2.10
start.bat 192.0.2.10 -p 1-1024 -t 0.5
```

## Limits

- It makes ordinary TCP connections. UDP is not scanned, and the target can log every attempt.
- Service names come from the port number. Nothing is asked of the service itself.
- A firewall that drops packets looks the same as a closed port.
- There are no automated tests yet.

Nothing is sent anywhere except to the target and your DNS server.

## License

MIT. colorama is under the BSD 3-Clause license and is downloaded from PyPI.
