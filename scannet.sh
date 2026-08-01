#!/bin/bash

# Skrypt do automatycznego skanowania sieci
# Wykrywa urządzenia, hosty, porty i usługi

# Kolory dla lepszej czytelności
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Sprawdzenie czy nmap jest zainstalowany
if ! command -v nmap &> /dev/null; then
    echo -e "${RED}BŁĄD: nmap nie jest zainstalowany!${NC}"
    echo "Zainstaluj nmap poleceniem:"
    echo "  Ubuntu/Debian: sudo apt install nmap"
    echo "  CentOS/RHEL: sudo yum install nmap"
    exit 1
fi


# Banner
clear
echo -e "${CYAN}╔════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║   AUTOMATYCZNY SKANER SIECI                ║${NC}"
echo -e "${CYAN}║   Wykrywanie urządzeń, portów i usług      ║${NC}"
echo -e "${CYAN}╚════════════════════════════════════════════╝${NC}"
echo ""

# Automatyczne wykrywanie interfejsu sieciowego i zakresu IP
echo -e "${YELLOW}[*] Wykrywanie konfiguracji sieci...${NC}"

# Pobierz aktywny interfejs (pomijając lo)
INTERFACE=$(ip route | grep default | awk '{print $5}' | head -n1)

if [ -z "$INTERFACE" ]; then
    echo -e "${RED}Nie można wykryć aktywnego interfejsu sieciowego!${NC}"
    exit 1
fi

# Pobierz adres IP i maskę sieci
IP_INFO=$(ip -4 addr show "$INTERFACE" | grep -oP '(?<=inet\s)\d+(\.\d+){3}/\d+' | head -n1)
IP_ADDRESS=$(echo "$IP_INFO" | cut -d'/' -f1)

# Pobierz faktyczny zakres sieci z tablicy routingu (bez zależności od ipcalc)
NETWORK=$(ip -4 route show dev "$INTERFACE" proto kernel scope link | awk 'NR == 1 {print $1}')

# Awaryjnie nmap poprawnie interpretuje również zapis adres-host/maska.
if [ -z "$NETWORK" ]; then
    NETWORK=$IP_INFO
fi

echo -e "${GREEN}✓ Interfejs: $INTERFACE${NC}"
echo -e "${GREEN}✓ Twoje IP: $IP_ADDRESS${NC}"
echo -e "${GREEN}✓ Sieć: $NETWORK${NC}"
echo ""

# Wybór trybu skanowania
echo -e "${CYAN}Wybierz tryb skanowania:${NC}"
echo "1) Szybkie skanowanie (ping + podstawowe porty)"
echo "2) Szczegółowe skanowanie (wszystkie porty + usługi)"
echo "3) Bardzo szybkie (tylko wykrywanie hostów)"
read -p "Wybór (1-3) [domyślnie 1]: " SCAN_MODE
SCAN_MODE=${SCAN_MODE:-1}

if [[ ! "$SCAN_MODE" =~ ^[1-3]$ ]]; then
    echo -e "${RED}Nieprawidłowy tryb skanowania: $SCAN_MODE${NC}"
    exit 2
fi

# Pliki tymczasowe
TMP_FILE="/tmp/network_scan_$$.txt"
HOSTS_FILE="${TMP_FILE}_hosts"
TARGETS_FILE="${TMP_FILE}_targets"
DISCOVERY_FILE="${TMP_FILE}_discovery"
PROGRESS_PID=""

cleanup() {
    if [ -n "$PROGRESS_PID" ]; then
        kill "$PROGRESS_PID" 2>/dev/null || true
        wait "$PROGRESS_PID" 2>/dev/null || true
    fi
    rm -f "$TMP_FILE" "$HOSTS_FILE" "$TARGETS_FILE" "$DISCOVERY_FILE"
}

trap cleanup EXIT
trap 'exit 130' INT TERM

echo ""
echo -e "${YELLOW}[*] Rozpoczynam skanowanie sieci $NETWORK...${NC}"
echo -e "${YELLOW}[*] To może potrwać kilka minut...${NC}"
echo ""

# Najpierw wykryj aktywne hosty. Dalsze skanowanie nie obejmuje całego /24.
DISCOVERY_TIMING="-T4"
if [ "$SCAN_MODE" = "3" ]; then
    DISCOVERY_TIMING="-T5"
fi

nmap -sn "$DISCOVERY_TIMING" "$NETWORK" \
    -oG "$HOSTS_FILE" -oN "$DISCOVERY_FILE" > /dev/null
awk '/Status: Up/ {print $2}' "$HOSTS_FILE" > "$TARGETS_FILE"
DISCOVERED_HOSTS=$(wc -l < "$TARGETS_FILE")
echo -e "${GREEN}✓ Wykryto aktywnych hostów: $DISCOVERED_HOSTS${NC}"

if [ "$DISCOVERED_HOSTS" -eq 0 ]; then
    cp "$DISCOVERY_FILE" "$TMP_FILE"
else
    case $SCAN_MODE in
        1)
            # Porty podstawowe oraz używane przez WaproPrint, Prinet i drukarki.
            QUICK_PORTS="21-23,25,53,80,110-111,135,139,143,443,445,515,554,631,1025,1110,1433,1883,2121,3000,3128,4000,5000,5432,5900-5901,6000-6002,6379,8000,8025,8080-8085,8090-8099,8100-8140,8180,8199-8200,8205,8300-8303,8443,8765,8787,8888,9000,9080,9090-9103,9443,18000-18002,18080,18090-18091,19443,24678,28081,28091-28094"
            nmap -Pn -T4 -p "$QUICK_PORTS" -iL "$TARGETS_FILE" \
                -oN "$TMP_FILE" > /dev/null
            ;;
        2)
            # Wszystkie porty tylko na aktywnych hostach; postęp co 15 sekund.
            echo -e "${YELLOW}[*] Skanuję 65535 portów na $DISCOVERED_HOSTS aktywnych hostach.${NC}"
            echo -e "${YELLOW}[*] Postęp będzie aktualizowany co 15 sekund.${NC}"

            SCAN_STARTED_AT=$(date +%s)
            (
                while sleep 15; do
                    ELAPSED=$(( $(date +%s) - SCAN_STARTED_AT ))
                    printf "${YELLOW}[.] Skan nadal trwa — %02d:%02d:%02d${NC}\n" \
                        $((ELAPSED / 3600)) $(((ELAPSED % 3600) / 60)) $((ELAPSED % 60))
                done
            ) &
            PROGRESS_PID=$!

            nmap -Pn -T4 -p- -sV -iL "$TARGETS_FILE" \
                -oN "$TMP_FILE" > /dev/null 2>&1
            SCAN_STATUS=$?

            kill "$PROGRESS_PID" 2>/dev/null || true
            wait "$PROGRESS_PID" 2>/dev/null || true
            PROGRESS_PID=""

            if [ "$SCAN_STATUS" -ne 0 ]; then
                echo -e "${RED}Szczegółowe skanowanie nie powiodło się (kod $SCAN_STATUS).${NC}"
                exit "$SCAN_STATUS"
            fi
            ;;
        3)
            # Raport z samego wykrywania hostów.
            cp "$DISCOVERY_FILE" "$TMP_FILE"
            ;;
    esac
fi

echo -e "${GREEN}✓ Skanowanie zakończone!${NC}"
echo ""

# Wyświetl wyniki w tabeli
echo -e "${CYAN}╔════════════════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║                         WYKRYTE URZĄDZENIA W SIECI                         ║${NC}"
echo -e "${CYAN}╠════════════════════════════════════════════════════════════════════════════╣${NC}"

# Nagłówek tabeli
printf "${CYAN}║${NC} %-15s ${CYAN}│${NC} %-25s ${CYAN}│${NC} %-28s ${CYAN}║${NC}\n" "IP ADDRESS" "HOSTNAME" "OTWARTE PORTY"
echo -e "${CYAN}╠════════════════════════════════════════════════════════════════════════════╣${NC}"

# Przetwarzanie wyników
if [ -f "$TMP_FILE" ]; then
    # Parsowanie wyników nmap
    awk '
    /Nmap scan report for/ {
        # Wyciągnij IP i hostname
        if ($5 ~ /^[0-9]/) {
            ip = $5
            hostname = "N/A"
        } else {
            hostname = $5
            gsub(/[()]/, "", $6)
            ip = $6
        }
        ports = ""
    }
    /^[0-9]+\/tcp/ {
        # Zbierz otwarte porty
        port = $1
        gsub(/\/tcp/, "", port)
        service = $3
        if (ports == "") {
            ports = port "(" service ")"
        } else {
            ports = ports ", " port "(" service ")"
        }
    }
    /MAC Address:/ {
        mac = $3
    }
    /Nmap scan report for/ && NR > 1 {
        # Wydrukuj poprzedni host
        if (prev_ip != "") {
            if (length(prev_ports) > 28) {
                prev_ports = substr(prev_ports, 1, 25) "..."
            }
            printf "║ %-15s │ %-25s │ %-28s ║\n", prev_ip, prev_hostname, (prev_ports ? prev_ports : "Brak otwartych")
        }
        prev_ip = ip
        prev_hostname = hostname
        prev_ports = ""
    }
    /^[0-9]+\/tcp/ {
        if (prev_ports == "") {
            prev_ports = port "(" service ")"
        } else if (length(prev_ports) < 25) {
            prev_ports = prev_ports ", " port "(" service ")"
        }
    }
    END {
        # Wydrukuj ostatni host
        if (prev_ip != "") {
            if (length(prev_ports) > 28) {
                prev_ports = substr(prev_ports, 1, 25) "..."
            }
            printf "║ %-15s │ %-25s │ %-28s ║\n", prev_ip, prev_hostname, (prev_ports ? prev_ports : "Brak otwartych")
        }
    }
    ' "$TMP_FILE" | while IFS= read -r line; do
        echo -e "${GREEN}$line${NC}"
    done
fi

echo -e "${CYAN}╚════════════════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Statystyki
TOTAL_HOSTS=$(grep -c "Nmap scan report" "$TMP_FILE" 2>/dev/null || echo "0")
HOSTS_UP=$(grep -c "Host is up" "$TMP_FILE" 2>/dev/null || echo "0")

echo -e "${YELLOW}Statystyki:${NC}"
echo -e "  • Przeskanowanych hostów: ${GREEN}$TOTAL_HOSTS${NC}"
echo -e "  • Aktywnych urządzeń: ${GREEN}$HOSTS_UP${NC}"
echo ""

# Zapisz szczegółowy raport
REPORT_FILE="network_scan_$(date +%Y%m%d_%H%M%S).txt"
cp "$TMP_FILE" "$REPORT_FILE"
echo -e "${GREEN}✓ Szczegółowy raport zapisany: $REPORT_FILE${NC}"

# Opcja wyświetlenia szczegółów
echo ""
read -p "Czy chcesz zobaczyć szczegółowe informacje o portach dla każdego hosta? (t/n): " SHOW_DETAILS

if [[ $SHOW_DETAILS == "t" || $SHOW_DETAILS == "T" ]]; then
    echo ""
    echo -e "${CYAN}════════════════════ SZCZEGÓŁOWE INFORMACJE ════════════════════${NC}"
    cat "$TMP_FILE"
fi

echo ""
echo -e "${GREEN}Skanowanie zakończone!${NC}"
