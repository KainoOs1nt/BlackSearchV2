import requests
import os
import json
import time
import sys
import base64
import csv
import shutil
from datetime import datetime
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor, as_completed
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from geopy.geocoders import Nominatim
from bs4 import BeautifulSoup

class SocialMediaFinder:
    def __init__(self, timeout=5):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.sites = {
            "vk": {"url": "https://vk.com/{}", "indicator": "такой страницы не существует"},
            "ok": {"url": "https://ok.ru/{}", "indicator": "ошибка 404"},
            "facebook": {"url": "https://www.facebook.com/{}", "indicator": "this page isn't available"},
            "instagram": {"url": "https://www.instagram.com/{}/", "indicator": "sorry, this page isn't available"},
            "twitter": {"url": "https://x.com/{}", "indicator": "this account doesn't exist"},
            "telegram": {"url": "https://t.me/{}", "indicator": "no such entity"},
            "tiktok": {"url": "https://www.tiktok.com/@{}", "indicator": "couldn't find this account"},
            "youtube": {"url": "https://www.youtube.com/@{}", "indicator": "not found"},
            "reddit": {"url": "https://www.reddit.com/user/{}/", "indicator": "page not found"},
            "twitch": {"url": "https://www.twitch.tv/{}", "indicator": "sorry, that page doesn't exist"},
            "discord": {"url": "https://discord.com/users/{}", "indicator": "404"},
            "snapchat": {"url": "https://www.snapchat.com/add/{}", "indicator": "not found"},
            "linkedin": {"url": "https://www.linkedin.com/in/{}", "indicator": "page not found"},
            "github": {"url": "https://github.com/{}", "indicator": "there isn't a github user"},
            "pinterest": {"url": "https://www.pinterest.com/{}/", "indicator": "user not found"},
            "medium": {"url": "https://medium.com/@{}", "indicator": "user not found"}
        }

    def check_profile(self, site_name, site_info, username):
        try:
            url = site_info["url"].format(username)
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 404:
                return site_name, url, False
            if site_info["indicator"].lower() in response.text.lower():
                return site_name, url, False
            return site_name, url, True
        except:
            return site_name, site_info["url"].format(username), None

    def find_profiles(self, username):
        found_profiles = []
        with ThreadPoolExecutor(max_workers=10) as executor:
            future_to_site = {
                executor.submit(self.check_profile, site_name, site_info, username): site_name
                for site_name, site_info in self.sites.items()
            }
            for future in as_completed(future_to_site):
                site_name, url, exists = future.result()
                if exists is True:
                    found_profiles.append((site_name, url))
        found_profiles.sort(key=lambda x: x[0])
        return found_profiles

class OSINTFinder:
    def __init__(self):
        self.networks = [
            "vk.com", "facebook.com", "instagram.com", "twitter.com", 
            "linkedin.com", "ok.ru", "my.mail.ru", "t.me", "youtube.com",
            "tiktok.com", "reddit.com", "pinterest.com", "flickr.com",
            "github.com", "behance.net", "livejournal.com", "odnoklassniki.ru",
            "xing.com", "meetup.com", "medium.com", "patreon.com"
        ]
        self.docs = [
            "docshare.yandex.ru", "slideshare.net", "scribd.com", 
            "issuu.com", "academia.edu", "researchgate.net"
        ]
        self.gov = [
            "rosfirm.ru", "egrul.nalog.ru", "kad.arbitr.ru", 
            "reestr-zalogov.ru", "bankrot.fedresurs.ru"
        ]
        self.financial = [
            "banki.ru", "sravni.ru", "finparty.ru"
        ]
    
    def spinner(self, duration=0.5):
        chars = ['|', '/', '-', '\\']
        for i in range(20):
            char = chars[i % len(chars)]
            sys.stdout.write(f'\rscanning {char}')
            sys.stdout.flush()
            time.sleep(duration / 20)
        sys.stdout.write('\rscan complete\n')
        sys.stdout.flush()
    
    def google_dork(self, query):
        return f"https://www.google.com/search?{urlencode({'q': query})}"
    
    def build_queries(self, target, inn=None, passport=None, phone=None):
        queries = []
        for net in self.networks:
            queries.extend([
                f'"{target}" site:{net}',
                f'intitle:"{target}" site:{net}',
                f'inurl:{target} site:{net}',
                f'"{target}" "profile" site:{net}',
                f'"{target}" OR "{target.split()[0] if " " in target else target}" site:{net}'
            ])
        doc_types = ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx']
        for site in self.docs:
            for dtype in doc_types:
                queries.append(f'"{target}" filetype:{dtype} site:{site}')
        queries.extend([
            f'"{target}" "research" site:academia.edu',
            f'"{target}" "publication" site:researchgate.net',
            f'"{target}" "author" site:google.com/scholar',
            f'"{target}" "thesis" filetype:pdf'
        ])
        for site in self.gov:
            queries.extend([
                f'"{target}" site:{site}',
                f'intitle:"{target}" site:{site}'
            ])
        for site in self.financial:
            queries.extend([
                f'"{target}" site:{site}',
                f'intext:"{target}" site:{site}'
            ])
        search_terms = [target]
        if inn: search_terms.append(inn)
        if passport: search_terms.append(passport)
        if phone: search_terms.append(phone)
        for term in search_terms:
            queries.extend([
                f'"{term}" "инн"',
                f'"{term}" site:nalog.ru',
                f'"{term}" "паспорт"',
                f'"{term}" "серия" "номер"',
                f'"{term}" "телефон"',
                f'"passport" "{term}"',
                f'intext:"{term}"',
                f'intitle:"{term}"',
                f'inurl:"{term}"'
            ])
        queries.extend([
            f'"{target}" "@gmail.com"',
            f'"{target}" "@mail.ru"',
            f'"{target}" "@yandex.ru"',
            f'intext:"{target}" "@gmail.com"',
            f'"{target}" "email" or "e-mail"'
        ])
        queries.extend([
            f'"{target}" "cv" or "resume" filetype:pdf',
            f'"{target}" "bio" site:wikipedia.org',
            f'"{target}" "speaker" site:slideshare.net',
            f'"{target}" "portfolio" site:behance.net',
            f'"{target}" "channel" site:youtube.com',
            f'"{target}" "blog" site:blogger.com'
        ])
        return queries
    
    def scan(self, target, inn=None, passport=None, phone=None):
        queries = self.build_queries(target, inn, passport, phone)
        results = []
        self.spinner(0.8)
        for i, query in enumerate(queries, 1):
            url = self.google_dork(query)
            results.append({
                'id': i,
                'query': query,
                'dork': url
            })
        return results

def get_folder_size(folder):
    total_size = 0
    for dirpath, _, filenames in os.walk(folder):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            if os.path.isfile(fp):
                total_size += os.path.getsize(fp)
    return total_size

def human_readable_size(size_bytes):
    for unit in ['Б', 'КБ', 'МБ', 'ГБ', 'ТБ']:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} ТБ"

def search_in_csv(file_path, query):
    results = []
    with open(file_path, encoding="utf-8", errors="ignore") as f:
        reader = csv.reader(f)
        for row_num, row in enumerate(reader, start=1):
            line = ",".join(row)
            if query.lower() in line.lower():
                results.append((row_num, line))
    return results

def search_in_txt(file_path, query):
    results = []
    with open(file_path, encoding="utf-8", errors="ignore") as f:
        for row_num, line in enumerate(f, start=1):
            if query.lower() in line.lower():
                results.append((row_num, line.strip()))
    return results

def search_in_json(file_path, query):
    results = []
    with open(file_path, encoding="utf-8", errors="ignore") as f:
        try:
            data = json.load(f)
        except Exception as e:
            return [("Ошибка", f"Не удалось загрузить JSON: {e}")]
        def recursive_search(obj, path="root"):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    recursive_search(v, f"{path}.{k}")
            elif isinstance(obj, list):
                for i, v in enumerate(obj):
                    recursive_search(v, f"{path}[{i}]")
            else:
                if query.lower() in str(obj).lower():
                    results.append((path, str(obj)))
        recursive_search(data)
    return results

def print_results(file_path, matches):
    print("\n" + "=" * 60)
    print(f"Файл: {file_path}")
    print("=" * 60)
    for row_num, line in matches:
        print(f"  Найдено ({row_num}): {line}")
    print("=" * 60)

def send_osint_request(query, limit=100, lang='ru', report_type='json'):
    url = 'https://leakosintapi.com/'
    data = {
        "token": '8411676537:Gfp30Bxu',
        "request": query,
        "limit": limit,
        "lang": lang,
        "type": report_type
    }
    try:
        response = requests.post(url, json=data, timeout=15)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}

def format_results(results):
    if "error" in results:
        print(f"Ошибка запроса: {results['error']}")
        return
    if not results.get("List"):
        print("Нет данных по вашему запросу.")
        return
    for source, data in results["List"].items():
        print(f"\nИсточник: {source}")
        print('-' * shutil.get_terminal_size().columns)
        for entry in data.get("Data", []):
            if isinstance(entry, dict):
                for key, value in entry.items():
                    print(f"{key:20}: {value}")
                print('-' * shutil.get_terminal_size().columns)
    print(f"\nСвободных запросов осталось: {results.get('free_requests_left', 'N/A')}")

def loading_animation(duration=3):
    animation = ["|", "/", "-", "\\"]
    for i in range(duration * 10):
        print(f"Идет обработка {animation[i % len(animation)]}", end='\r')
        time.sleep(0.1)
    print()

def sudrf_search(name):
    results = {
        "source": "sudrf.ru",
        "query": name,
        "timestamp": datetime.now().isoformat(),
        "results": []
    }
    url = f"https://sudrf.ru/index.php?id=300&search%5Bname%5D={name.replace(' ', '+')}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        html_results = soup.find_all("div", class_="result-item")
        if not html_results:
            results["status"] = "no_results"
            return results
        results["status"] = "success"
        results["count"] = len(html_results)
        for i, res in enumerate(html_results[:10], 1):
            text = res.get_text(strip=True)
            if text:
                text = ' '.join(text.split())
                results["results"].append({
                    "id": i,
                    "text": text
                })
    except requests.exceptions.RequestException as e:
        results["status"] = "network_error"
        results["error"] = str(e)
    except Exception as e:
        results["status"] = "error"
        results["error"] = str(e)
    return results

def kad_arbitr_search(name):
    results = {
        "source": "kad.arbitr.ru",
        "query": name,
        "timestamp": datetime.now().isoformat(),
        "results": []
    }
    session = requests.Session()
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }
    try:
        response = session.get("https://kad.arbitr.ru", headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        form = soup.find("form", {"id": "searchForm"})
        if not form:
            results["status"] = "error"
            results["error"] = "Search form not found"
            return results
        search_url = "https://kad.arbitr.ru/Kad/Search"
        data = {
            "Sides[0].Name": name,
            "Page": 1,
            "Count": 10
        }
        response = session.post(search_url, headers=headers, data=data, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        results_table = soup.find("table", class_="resultTable")
        if not results_table:
            results["status"] = "no_results"
            return results
        rows = results_table.find_all("tr")[1:]  # Skip header
        results["status"] = "success"
        results["count"] = len(rows)
        for i, row in enumerate(rows[:10], 1):
            cells = row.find_all("td")
            if cells:
                text = ' '.join(cells[0].get_text(strip=True).split())
                results["results"].append({
                    "id": i,
                    "text": text
                })
    except requests.exceptions.RequestException as e:
        results["status"] = "network_error"
        results["error"] = str(e)
    except Exception as e:
        results["status"] = "error"
        results["error"] = str(e)
    return results

def fssp_search(query):
    results = {
        "source": "fssp.gov.ru",
        "query": query,
        "timestamp": datetime.now().isoformat(),
        "results": []
    }
    url = f"https://fssp.gov.ru/search/?type=physical&query={query.replace(' ', '+')}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        results_table = soup.find("table", class_="results")
        if not results_table:
            results["status"] = "no_results"
            return results
        rows = results_table.find_all("tr")[1:]  # Skip header
        results["status"] = "success"
        results["count"] = len(rows)
        for i, row in enumerate(rows[:10], 1):
            text = row.get_text(strip=True)
            if text:
                text = ' '.join(text.split())
                results["results"].append({
                    "id": i,
                    "text": text
                })
    except requests.exceptions.RequestException as e:
        results["status"] = "network_error"
        results["error"] = str(e)
    except Exception as e:
        results["status"] = "error"
        results["error"] = str(e)
    return results

def nalog_ip_search(query):
    results = {
        "source": "egrul.nalog.ru",
        "query": query,
        "timestamp": datetime.now().isoformat(),
        "results": []
    }
    url = f"https://egrul.nalog.ru/search?query={query.replace(' ', '+')}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        results_list = soup.find_all("div", class_="res-row")
        if not results_list:
            results["status"] = "no_results"
            return results
        results["status"] = "success"
        results["count"] = len(results_list)
        for i, res in enumerate(results_list[:10], 1):
            text = res.get_text(strip=True)
            if text:
                text = ' '.join(text.split())
                results["results"].append({
                    "id": i,
                    "text": text
                })
    except requests.exceptions.RequestException as e:
        results["status"] = "network_error"
        results["error"] = str(e)
    except Exception as e:
        results["status"] = "error"
        results["error"] = str(e)
    return results

def userbox_search(query):
    url = "https://api.userbox.io/v1/search"
    headers = {
        "Authorization": f"Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJjcmVhdGVkX2F0IjoxNzI1MTk2NzMwLCJhcHBfaWQiOjE3MjUxOTY3MzB9.qG_GQCdZqvUHSHd0yGpnPiUGKo-KRsgNnMo8ZDpRItg",
        "Content-Type": "application/json"
    }
    data = {"query": query}
    try:
        response = requests.post(url, headers=headers, json=data, timeout=15)
        response.raise_for_status()
        results = response.json()
        print("\nРезультат Userbox поиска:")
        print(json.dumps(results, indent=4, ensure_ascii=False))
        return results
    except requests.exceptions.RequestException as e:
        print("\nОшибка Userbox поиска:")
        print(json.dumps({"error": str(e)}, indent=4, ensure_ascii=False))
        return {"error": str(e)}

def display_results(data, source_name):
    print(f"\n{source_name}")
    print("-" * shutil.get_terminal_size().columns)
    if data["status"] == "success":
        print(f"Найдено результатов: {data['count']}")
        for result in data["results"]:
            print(f"ID: {result['id']}")
            print(f"Текст: {result['text']}")
            print("-" * shutil.get_terminal_size().columns)
    elif data["status"] == "no_results":
        print("Результаты не найдены")
    else:
        print(f"Ошибка: {data.get('error', 'Неизвестная ошибка')}")
    print()

def universal_search():
    DATA_FOLDER = "data"
    print("\nВыберите тип универсального поиска:")
    print("1. Поиск по LeakOsint")
    print("2. Поиск по локальной базе данных")
    print("3. Поиск по судебным делам")
    print("4. Поиск по Userbox")
    print("0. Назад в главное меню")
    choice = Prompt.ask("Выберите вариант: ").strip()

    if choice == "0":
        return
    elif choice == "1":
        print("\nЗапущен поиск по LeakOsint...")
        query = Prompt.ask("Введите запрос для анализа (или 'exit' для выхода): ").strip()
        if query.lower() in ['exit', 'выход', 'quit']:
            return
        if query:
            loading_animation()
            results = send_osint_request(query)
            format_results(results)
    elif choice == "2":
        print("\nЗапущен поиск по локальной базе данных...")
        folder_size = get_folder_size(DATA_FOLDER)
        print("=" * 60)
        print(f"Поиск в папке: {DATA_FOLDER}")
        print(f"Общий размер базы: {human_readable_size(folder_size)}")
        print("=" * 60)
        query = Prompt.ask("Введите строку для поиска: ").strip()
        found_any = False
        for root, _, files in os.walk(DATA_FOLDER):
            for file in files:
                file_path = os.path.join(root, file)
                if file.endswith(".csv"):
                    matches = search_in_csv(file_path, query)
                elif file.endswith(".txt"):
                    matches = search_in_txt(file_path, query)
                elif file.endswith(".json"):
                    matches = search_in_json(file_path, query)
                else:
                    continue
                if matches:
                    found_any = True
                    print_results(file_path, matches)
        if not found_any:
            print("\nСовпадений не найдено.")
    elif choice == "3":
        print("\nЗапущен поиск по судебным делам...")
        all_results = {
            "search_query": "",
            "search_type": "",
            "timestamp": datetime.now().isoformat(),
            "sources": {}
        }
        print("1. Поиск по ФИО")
        print("2. Поиск по ИНН")
        print("0. Назад в главное меню")
        choice = Prompt.ask("Выберите вариант: ").strip()
        if choice == "0":
            return
        if choice == "1":
            query = Prompt.ask("Введите ФИО для поиска: ").strip()
            search_type = "ФИО"
        elif choice == "2":
            query = Prompt.ask("Введите ИНН для поиска: ").strip()
            search_type = "ИНН"
        else:
            print("Неверный выбор")
            return
        if not query:
            print("Запрос не может быть пустым")
            return
        all_results["search_query"] = query
        all_results["search_type"] = search_type
        print(f"\nРезультаты поиска: {query}")
        print("Выполняется поиск...")
        sudrf_data = sudrf_search(query)
        all_results["sources"]["sudrf"] = sudrf_data
        display_results(sudrf_data, "Суды общей юрисдикции")
        kad_data = kad_arbitr_search(query)
        all_results["sources"]["kad_arbitr"] = kad_data
        display_results(kad_data, "Арбитражные суды")
        fssp_data = fssp_search(query)
        all_results["sources"]["fssp"] = fssp_data
        display_results(fssp_data, "ФССП")
        nalog_data = nalog_ip_search(query)
        all_results["sources"]["nalog"] = nalog_data
        display_results(nalog_data, "ИП и юрлица")
        total_results = sum(len(source["results"]) for source in all_results["sources"].values() 
                            if source["status"] == "success")
        print(f"Всего найдено: {total_results}")
    elif choice == "4":
        print("\nЗапущен поиск по Userbox...")
        query = Prompt.ask("Введите email, ник или телефон для поиска: ").strip()
        if query.lower() in ['exit', 'выход', 'quit']:
            return
        if query:
            print("Выполняется поиск...")
            userbox_search(query)
    else:
        print("\nНеверный выбор, попробуйте снова.")
    input("\nНажмите Enter для возврата в меню...")

console = Console()

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def display_banner():
    banner = """
 ▄▄▄▄    ██▓    ▄▄▄       ▄████▄   ██ ▄█▀     ██████ ▓█████ ▄▄▄       ██▀███   ▄████▄   ██░ ██ 
▓█████▄ ▓██▒   ▒████▄    ▒██▀ ▀█   ██▄█▒    ▒██    ▒ ▓█   ▀▒████▄    ▓██ ▒ ██▒▒██▀ ▀█  ▓██░ ██▒
▒██▒ ▄██▒██░   ▒██  ▀█▄  ▒▓█    ▄ ▓███▄░    ░ ▓██▄   ▒███  ▒██  ▀█▄  ▓██ ░▄█ ▒▒▓█    ▄ ▒██▀▀██░
▒██░█▀  ▒██░   ░██▄▄▄▄██ ▒▓▓▄ ▄██▒▓██ █▄      ▒   ██▒▒▓█  ▄░██▄▄▄▄██ ▒██▀▀█▄  ▒▓▓▄ ▄██▒░▓█ ░██ 
░▓█  ▀█▓░██████▒▓█   ▓██▒▒ ▓███▀ ░▒██▒ █▄   ▒██████▒▒░▒████▒▓█   ▓██▒░██▓ ▒██▒▒ ▓███▀ ░░▓█▒░██▓
░▒▓███▀▒░ ▒░▓  ░▒▒   ▓▒█░░ ░▒ ▒  ░▒ ▒▒ ▓▒   ▒ ▒▓▒ ▒ ░░░ ▒░ ░▒▒   ▓▒█░░ ▒▓ ░▒▓░░ ░▒ ▒  ░ ▒ ░░▒░▒
▒░▒   ░ ░ ░ ▒  ░ ▒   ▒▒ ░  ░  ▒   ░ ░▒ ▒░   ░ ░▒  ░ ░ ░ ░  ░ ▒   ▒▒ ░  ░▒ ░ ▒░  ░  ▒    ▒ ░▒░ ░
 ░    ░   ░ ░    ░   ▒   ░        ░ ░░ ░    ░  ░  ░     ░    ░   ▒     ░░   ░ ░         ░  ░░ ░
 ░          ░  ░     ░  ░░ ░      ░  ░            ░     ░  ░     ░  ░   ░     ░ ░       ░  ░  ░
      ░                  ░                                                    ░       
[Coder by @Kaino_Os1nt] - [Version 2.0]
"""
    console.print(Panel(banner, expand=False, style="grey78"))

def display_menu():
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column("Левая колонка", style="grey78")
    table.add_column("Правая колонка", style="grey78")
    menu_items = [
        "1. Анализ номера телефона",
        "2. Анализ электронной почты",
        "3. Поиск по соц.сетям",
        "4. Анализ IP адреса",
        "5. Поиск по координатам",
        "6. Универсальный поиск",
        "7. Поиск по банковской карте",
        "8. Google Dork поиск",
        "9. Поиск по DeepSearch",
        "10. Выйти из программы"
    ]
    left_column = menu_items[:5]
    right_column = menu_items[5:]
    for i in range(max(len(left_column), len(right_column))):
        left = left_column[i] if i < len(left_column) else ""
        right = right_column[i] if i < len(right_column) else ""
        table.add_row(left, right)
    console.print(Panel(table, title="Меню", expand=False, style="grey78"))

def render_profiles(profiles):
    if not profiles:
        console.print("\nПрофили не найдены", style="white")
        return
    t = Table(show_header=True, header_style="white", box=None, padding=(0, 1))
    t.add_column("№", style="white", justify="right")
    t.add_column("Сайт", style="white")
    t.add_column("URL", style="white")
    for i, (site_name, url) in enumerate(sorted(profiles), 1):
        t.add_row(str(i), site_name, url)
    console.print("\nНайденные профили", style="white")
    console.print(t)

def analyze_phone(number: str):
    API_KEY = "a077fc9b09464116b9623401175cb742"
    url = "https://phonevalidation.abstractapi.com/v1/"
    params = {
        "api_key": API_KEY,
        "phone": number
    }
    try:
        response = requests.get(url, params=params)
        data = response.json()
        result = {
            "valid": data.get("valid"),
            "international_format": data.get("format", {}).get("international"),
            "local_format": data.get("format", {}).get("local"),
            "country_code": data.get("country", {}).get("code"),
            "country_name": data.get("country", {}).get("name"),
            "location": data.get("location"),
            "carrier": data.get("carrier"),
            "type": data.get("type")
        }
        print("\nРезультат анализа номера телефона:")
        print(json.dumps(result, indent=4, ensure_ascii=False))
    except Exception as e:
        print("\nОшибка:")
        print(json.dumps({"error": str(e)}, indent=4, ensure_ascii=False))

def check_email_abstract(email: str) -> dict:
    ABSTRACT_API_KEY = "408fb9785055473cb89ee096206aec67"
    params = {
        "api_key": ABSTRACT_API_KEY,
        "email": email
    }
    response = requests.get("https://emailvalidation.abstractapi.com/v1/", params=params)
    if response.status_code == 200:
        return response.json()
    else:
        return {}

def check_email_leaks(email: str) -> list:
    LEAKCHECK_URL = "https://leakcheck.io/api"
    try:
        response = requests.get(f"{LEAKCHECK_URL}?email={email}")
        if response.status_code == 200:
            data = response.json()
            return data.get("breaches", [])
        else:
            return []
    except Exception:
        return []

def analyze_email(email: str):
    data = check_email_abstract(email)
    leaks = check_email_leaks(email)
    report = {
        "email": email,
        "format_valid": data.get('is_valid_format', {}).get('value', False),
        "domain": data.get('domain', None),
        "domain_name": data.get('domain', 'Unknown').split('.')[0] if data.get('domain') else None,
        "mx_found": data.get('is_mx_found', {}).get('value', False),
        "deliverability": data.get('deliverability', "UNKNOWN"),
        "is_free_email": data.get('is_free_email', {}).get('value', False),
        "is_disposable_email": data.get('is_disposable_email', {}).get('value', False),
        "leaks": leaks
    }
    print("\nРезультат анализа email:")
    print(json.dumps(report, indent=4, ensure_ascii=False))

def analyze_ip(ip):
    ABSTRACT_API_KEY = "acd693bab3a942d3a2ebe5621a99e161"
    result = {}
    try:
        response_ipapi = requests.get(f"http://ip-api.com/json/{ip}?fields=status,message,country,regionName,city,isp,org,as,query")
        data_ipapi = response_ipapi.json()
        if data_ipapi['status'] == 'success':
            result['ip_api'] = {
                "ip": data_ipapi['query'],
                "country": data_ipapi['country'],
                "region": data_ipapi['regionName'],
                "city": data_ipapi['city'],
                "isp": data_ipapi['isp'],
                "org": data_ipapi['org'],
                "asn": data_ipapi['as']
            }
        else:
            result['ip_api'] = {"error": data_ipapi['message']}
    except Exception as e:
        result['ip_api'] = {"error": str(e)}
    try:
        url_abstract = f"https://ipgeolocation.abstractapi.com/v1/?api_key={ABSTRACT_API_KEY}&ip_address={ip}"
        response_abs = requests.get(url_abstract, timeout=5)
        data_abs = response_abs.json()
        result['abstract_api'] = data_abs
    except Exception as e:
        result['abstract_api'] = {"error": str(e)}
    print("\nРезультат анализа IP адреса:")
    print(json.dumps(result, indent=4, ensure_ascii=False))

def get_location_info(latitude, longitude):
    geolocator = Nominatim(user_agent="geo_search_app")
    try:
        location = geolocator.reverse((latitude, longitude), language='ru')
        if location:
            address = location.raw.get('address', {})
            return {
                "Страна": address.get('country', 'Не найдено'),
                "Регион": address.get('state', 'Не найдено'),
                "Город": address.get('city', address.get('town', address.get('village', 'Не найдено'))),
                "Улица": address.get('road', 'Не найдено'),
                "Почтовый индекс": address.get('postcode', 'Не найдено')
            }
        else:
            return {"Ошибка": "Адрес не найден"}
    except Exception as e:
        return {"Ошибка": str(e)}

def analyze_coordinates(latitude, longitude):
    result = get_location_info(latitude, longitude)
    print("\nРезультат анализа координат:")
    print("_" * 50)
    for key, value in result.items():
        print(f"{key}: {value}")
    print("_" * 50)

def bin_lookup(bin_number):
    url = f"https://lookup.binlist.net/{bin_number}"
    headers = {"Accept-Version": "3"}
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        data = response.json()
        print("\nРезультат анализа банковской карты:")
        print("________________________________________")
        print(f"[+] BIN: {bin_number}")
        print(f"[+] Схема (ПС): {data.get('scheme')}")
        print(f"[+] Тип карты: {data.get('type')}")
        print(f"[+] Бренд: {data.get('brand')}")
        print(f"[+] Банк: {data.get('bank', {}).get('name')}")
        print(f"[+] Страна: {data.get('country', {}).get('name')}")
        print("________________________________________")
    else:
        print("\nРезультат анализа банковской карты:")
        print("________________________________________")
        print("[+] Ошибка: BIN не найден или API недоступен")
        print("________________________________________")

def google_dork_search(target, inn=None, passport=None, phone=None):
    scanner = OSINTFinder()
    print(f"\nЦель: {target}")
    if inn: print(f"ИНН: {inn}")
    if passport: print(f"Паспорт: {passport}")
    if phone: print(f"Телефон: {phone}")
    print("\nИнициируется Google Dork поиск")
    results = scanner.scan(target, inn, passport, phone)
    if results:
        output = {
            "target": target,
            "inn": inn,
            "passport": passport,
            "phone": phone,
            "timestamp": datetime.now().isoformat(),
            "total_dorks": len(results),
            "dorks": results
        }
        print("\nРезультат Google Dork поиска:")
        print(json.dumps(output, indent=2, ensure_ascii=False))
    else:
        print("\nРезультаты не найдены")

def depsearch_query(query):
    _token_encoded = b'eHhjZFZ5WWdJdmZFUFhkRHZoeWtud095eTZxdGhKcW4='
    TOKEN = base64.b64decode(_token_encoded).decode()
    BASE_URL = "https://api.depsearch.digital/quest="
    url = f"{BASE_URL}{query}?token={TOKEN}&lang=ru"
    try:
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        return {"error": str(e)}

def deepsearch(search_type, query):
    if not query:
        print("\nОшибка: запрос обязателен для ввода")
        return
    print(f"\nИнициируется DeepSearch по { 'телефону' if search_type == '1' else 'email' }: {query}")
    result = depsearch_query(query)
    print("\nРезультат DeepSearch:")
    print(json.dumps(result, ensure_ascii=False, indent=4))

def main():
    finder = SocialMediaFinder()
    while True:
        clear_screen()
        display_banner()
        display_menu()
        choice = Prompt.ask("\nВыберите действие", default="10")
        if not choice.isdigit() or int(choice) not in range(1, 11):
            continue
        if choice == "1":
            clear_screen()
            phone_number = Prompt.ask("Введите номер телефона (в формате +79991234567): ").strip()
            if phone_number:
                analyze_phone(phone_number)
            input("\nНажмите Enter для возврата в меню...")
            continue
        if choice == "2":
            clear_screen()
            email = Prompt.ask("Введите email для анализа: ").strip()
            if email:
                analyze_email(email)
            input("\nНажмите Enter для возврата в меню...")
            continue
        if choice == "3":
            clear_screen()
            username = Prompt.ask("Введите никнейм").strip()
            if username:
                profiles = finder.find_profiles(username)
                render_profiles(profiles)
            input("\nНажмите Enter для возврата в меню...")
            continue
        if choice == "4":
            clear_screen()
            ip = Prompt.ask("Введите IP для анализа: ").strip()
            if ip:
                analyze_ip(ip)
            input("\nНажмите Enter для возврата в меню...")
            continue
        if choice == "5":
            clear_screen()
            try:
                latitude = Prompt.ask("Введите широту: ").strip()
                longitude = Prompt.ask("Введите долготу: ").strip()
                if latitude and longitude:
                    latitude = float(latitude)
                    longitude = float(longitude)
                    analyze_coordinates(latitude, longitude)
            except ValueError:
                print("\nОшибка: введите корректные числа для широты и долготы.")
            input("\nНажмите Enter для возврата в меню...")
            continue
        if choice == "6":
            clear_screen()
            universal_search()
            continue
        if choice == "7":
            clear_screen()
            bin_number = Prompt.ask("Введите первые 6-8 цифр карты: ").strip()
            if bin_number:
                bin_lookup(bin_number)
            input("\nНажмите Enter для возврата в меню...")
            continue
        if choice == "8":
            clear_screen()
            target = Prompt.ask("Введите полное имя: ").strip()
            if not target:
                print("\nОшибка: имя обязательно для ввода")
                input("\nНажмите Enter для возврата в меню...")
                continue
            inn = Prompt.ask("Введите ИНН (нажмите Enter, чтобы пропустить): ").strip() or None
            passport = Prompt.ask("Введите паспорт (нажмите Enter, чтобы пропустить): ").strip() or None
            phone = Prompt.ask("Введите телефон (нажмите Enter, чтобы пропустить): ").strip() or None
            google_dork_search(target, inn, passport, phone)
            input("\nНажмите Enter для возврата в меню...")
            continue
        if choice == "9":
            clear_screen()
            print("Выберите тип поиска:")
            print("1 - Поиск по номеру телефона")
            print("2 - Поиск по email")
            search_type = Prompt.ask("Введите номер варианта (1 или 2): ").strip()
            if search_type == "1":
                query = Prompt.ask("Введите номер телефона (например +79639452743): ").strip()
                deepsearch(search_type, query)
            elif search_type == "2":
                query = Prompt.ask("Введите email: ").strip()
                deepsearch(search_type, query)
            else:
                print("\nНеверный выбор.")
            input("\nНажмите Enter для возврата в меню...")
            continue
        if choice == "10":
            break

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Программа завершена")
    except Exception as e:
        print(f"Ошибка: {str(e)}")
    finally:
        clear_screen()