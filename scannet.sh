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
IP_INFO=$(ip -4 addr show $INTERFACE | grep -oP '(?<=inet\s)\d+(\.\d+){3}/\d+' | head -n1)
IP_ADDRESS=$(echo $IP_INFO | cut -d'/' -f1)
CIDR=$(echo $IP_INFO | cut -d'/' -f2)

# Oblicz zakres sieci
NETWORK=$(ipcalc -n $IP_INFO 2>/dev/null | grep Network | awk '{print $2}' || echo "$IP_INFO")

# Jeśli ipcalc nie jest dostępny, użyj prostszej metody
if [ -z "$NETWORK" ] || [ "$NETWORK" == "$IP_INFO" ]; then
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

# Plik tymczasowy
TMP_FILE="/tmp/network_scan_$$.txt"

echo ""
echo -e "${YELLOW}[*] Rozpoczynam skanowanie sieci $NETWORK...${NC}"
echo -e "${YELLOW}[*] To może potrwać kilka minut...${NC}"
echo ""

# Wykonaj skanowanie w zależności od trybu
case $SCAN_MODE in
    1)
        # Szybkie skanowanie - najczęstsze porty
        nmap -sn $NETWORK -oG - | grep "Up" > "${TMP_FILE}_hosts"
        nmap -T4 -F $NETWORK -oN "$TMP_FILE" > /dev/null 2>&1
        ;;
    2)
        # Szczegółowe skanowanie
        nmap -sn $NETWORK -oG - | grep "Up" > "${TMP_FILE}_hosts"
        nmap -T4 -p- -sV $NETWORK -oN "$TMP_FILE" > /dev/null 2>&1
        ;;
    3)
        # Bardzo szybkie - tylko hosty
        nmap -sn -T5 $NETWORK -oG - | grep "Up" > "${TMP_FILE}_hosts"
        nmap -sn -T5 $NETWORK -oN "$TMP_FILE" > /dev/null 2>&1
        ;;
esac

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

# Cleanup
rm -f "${TMP_FILE}" "${TMP_FILE}_hosts"

echo ""
echo -e "${GREEN}Skanowanie zakończone!${NC}"