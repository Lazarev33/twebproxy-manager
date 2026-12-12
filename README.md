<div align="center">

<h1>TWebProxy</h1>

**Telegram WEB Proxy Manager**

Свой Telegram-прокси. Свой домен. Свои серверы.

[![Release](https://img.shields.io/badge/v0.9.0--rc4-prerelease-229ED9?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Lazarev33/twebproxy-manager/releases/tag/v0.9.0-rc4)
![Platform](https://img.shields.io/badge/Linux-x86__64-31363f?style=for-the-badge&logo=linux&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-WEB_Proxy-229ED9?style=for-the-badge&logo=telegram&logoColor=white)

![Debian / Ubuntu](https://img.shields.io/badge/Debian%20%2F%20Ubuntu-supported-64748b?style=flat-square)
![TLS](https://img.shields.io/badge/HTTPS-ACME-64748b?style=flat-square)
![Bridge](https://img.shields.io/badge/Bridge-WireGuard%20%2F%20SSH-64748b?style=flat-square)
![Languages](https://img.shields.io/badge/CLI-RU%20%2F%20EN-64748b?style=flat-square)

[Установка](#быстрая-установка) · [Возможности](#возможности) · [Интерфейс](#интерфейс) · [Как это работает](#как-это-работает) · [Документация](#документация)

</div>

---

TWebProxy разворачивает и обслуживает Telegram WEB Proxy на Linux VPS. Настройте домен, получите HTTPS-сертификат и ссылку для Telegram. Управляйте сайтом, профилями, трафиком и зарубежной нодой из одного терминального меню.

## Быстрая установка

**Подготовьте VPS:**

| Система | Доступ | Сеть |
| :--- | :--- | :--- |
| Debian / Ubuntu, x86_64, systemd, nftables | root, curl, tar, sha256sum | Публичный IPv4, A-запись домена, свободные TCP 80/443 для автоматического HTTPS |

Для Bridge действуют дополнительные [ограничения совместимости](#совместимость-и-ограничения).

Подключитесь к новому VPS по SSH под root и вставьте блок целиком:

```bash
(
  umask 077
  archive=twebproxy-manager-v0.9.0-rc4-distribution.tar.gz
  work=$(mktemp -d /root/twebproxy-rc4.XXXXXXXX) &&
  cd "$work" &&
  curl -fsSL --proto '=https' --proto-redir '=https' \
    "https://github.com/Lazarev33/twebproxy-manager/releases/download/v0.9.0-rc4/$archive" -o "$archive" &&
  printf '%s  %s\n' '89d744ff45d08b843423ddda624907fea7fe7b0430fd561391def1018e4114b5' "$archive" | sha256sum --strict -c - &&
  tar -xzf "$archive" &&
  bash ./twebproxy-manager.sh
)
```

Команда загружает полный RC4, проверяет закреплённый SHA-256 и запускает менеджер только после успешной проверки. Сверьте хеш с доверенным источником. Архив и распакованные файлы остаются в отдельном каталоге под `/root`.

В меню выберите **«Быстрая настройка»**, укажите домен в ASCII/ACE-формате и следуйте подсказкам. После установки:

```bash
sudo twebproxy
```

Выберите **«Подключить Telegram»**, нужный профиль и откройте ссылку в приложении. Не публикуйте эту ссылку: она содержит секрет подключения.

> [!NOTE]
> RC4 — предварительный выпуск, а не стабильная версия 1.0. [Результаты испытаний](docs/rc4/ACCEPTANCE.md) · [Скачать релиз](https://github.com/Lazarev33/twebproxy-manager/releases/tag/v0.9.0-rc4)

<details>
<summary><b>Ручная установка и обновление</b></summary>

Для ручной установки скачайте архив `twebproxy-manager-v0.9.0-rc4-distribution.tar.gz` и его `.sha256` из релиза. Независимо сверьте опубликованный SHA-256:

```bash
sha256sum --strict -c twebproxy-manager-v0.9.0-rc4-distribution.tar.gz.sha256 &&
mkdir twebproxy-rc4 &&
tar -xzf twebproxy-manager-v0.9.0-rc4-distribution.tar.gz -C twebproxy-rc4 &&
cd twebproxy-rc4 &&
sudo bash twebproxy-manager.sh
```

Для обновления RC2/RC3 сохраните релизный `install.sh` рядом с архивом и его `.sha256`. Передайте проверенный SHA-256 runtime:

```bash
sudo bash install.sh APPROVED_RUNTIME_SHA256
```

Не запускайте отдельно скачанный Manager без полного дистрибутива. SHA-256 не заменяет подпись релиза. Для RC1 Bridge сначала выполните [миграцию](docs/RC1-BRIDGE-MIGRATION.md).

[Инструкция по обновлению и откату](docs/RC4-OPERATIONS.md#обновить-rc3-и-при-необходимости-откатить)

</details>

## Возможности

| | |
| :--- | :--- |
| **Quick Setup** — установка зависимостей, настройка домена, HTTPS и первого профиля. | **Bridge** — подключение доверенного зарубежного VPS по SSH, автоматическое развёртывание, WireGuard или SSH для передачи данных. |
| **Профили Telegram** — получение ссылок, смена и отзыв профилей. | **Сайт и TLS** — встроенная страница, публикация своих файлов, подключение локального приложения, восстановление сайта. |
| **Мониторинг** — состояние служб и туннеля, скорость и объём трафика, CPU и память прокси, история измерений. | **Обслуживание** — диагностика, ремонт, проверяемое обновление, откат и штатное удаление. |

## Интерфейс

Фрагмент реальной записи терминала RC4. Домен в записи заменён на пример; показатели относятся к моменту испытания.

```text
TWebProxy Manager · v0.9.0-rc4
----------------------------------------------

proxy.example
Инфраструктура
  [НОРМА]
Транспорт
  SSH
Связь с зарубежным сервером
  [НОРМА]
Удалённое управление
  [НОРМА]
HTTPS
  HTTPS проверен · Дней до
истечения: 89

Главное меню:
  [1] Подключить Telegram
  [2] Мониторинг и трафик
  [3] Сайт и HTTPS
  [4] Управление прокси
  [5] Диагностика и логи
  [6] Обновление и откат
  [7] Зарубежные узлы / Мост
  [8] Язык и оформление
  [0] Выход
>
```

[Полная запись на русском](docs/previews/rc4-ru.txt) · [English terminal preview](docs/previews/rc4-en.txt)

## Как это работает

### Local — один сервер

Весь трафик проходит через HTTPS-фронтенд и официальный `tproxy-server`. Обычные HTTP-запросы обслуживаются сайтом, прокси-подключения передаются локальному stock MTProxy. Зарубежный сервер не требуется.

```mermaid
flowchart TB
    T["Telegram"] -->|"HTTPS / WSS"| F
    B["Браузер"] -->|"HTTPS"| F

    subgraph VPS["VPS · Local"]
        F["Caddy / Nginx · TCP 443"]
        R["tproxy-server · loopback"]
        W["Статический сайт / локальное веб-приложение"]
        M["stock MTProxy · закрытый backend"]
        F --> R
        R -->|"HTTP сайта"| W
        R -->|"Прокси"| M
    end

    M --> D["Telegram DC"]
```

### Bridge — Entry + Exit

Два VPS работают как один управляемый прокси. Домен, HTTPS, сайт и relay остаются на Entry. Manager автоматически настраивает доверенный Exit и подключает его через WireGuard или SSH. В Telegram используется только ссылка на Entry.

```mermaid
flowchart TB
    T["Telegram"] -->|"HTTPS / WSS"| F
    B["Браузер"] -->|"HTTPS"| F

    subgraph ENTRY["RU Entry · публичный домен"]
        F["Caddy / Nginx · TCP 443"]
        R["tproxy-server · loopback"]
        W["Статический сайт / локальное веб-приложение"]
        P["TCP forwarder · loopback"]
        C["Manager / Controller"]
        F --> R
        R -->|"HTTP сайта"| W
        R -->|"Прокси"| P
    end

    subgraph EXIT["Foreign Exit · доверенный VPS"]
        M["stock MTProxy · закрытый backend"]
        A["Bridge Agent"]
    end

    P -->|"WireGuard или SSH · данные"| M
    C -.->|"Отдельный SSH · управление"| A
    M --> D["Telegram DC"]
```

Локальный MTProxy подключённого Bridge-инстанса останавливается после переключения на Exit; остальные Local-инстансы могут продолжать работу. Manager и Controller управляют инфраструктурой, но не передают клиентский трафик. Exit не принимает публичные подключения Telegram.

[Подробнее об архитектуре и границах доверия](docs/ARCHITECTURE.md).

## Совместимость и ограничения

- Caddy рекомендуется для новой установки; Nginx поддерживается в проверенных конфигурациях. Bridge launcher ограничен x86_64 и CPython 3.12/3.14; это не гарантия совместимости всех систем с этими параметрами.
- Bridge поддерживает один управляемый Exit и один профиль в рамках подключения. Root на Exit входит в доверенную границу и может получить секрет профиля.
- Статистика относится к прокси, а не всему VPS. История пополняется при измерениях; отсутствующие данные не подменяются оценками.
- Доступность зависит от сети. STOCK — сетевой режим по умолчанию. Экспериментальные режимы требуют согласия оператора.
- Проверяйте подключение в самом Telegram: состояние служб и синтетический протокольный тест не заменяют реальный клиент. Полная матрица устройств, перезапусков и подписанный канал обновлений ещё не приняты.

TWebProxy не является универсальным VPN. [Безопасность и модель доверия](docs/SECURITY.md).

## Разработка

| Версия | Направление |
| :--- | :--- |
| **RC4** · опубликован | Надёжность установки, управление сайтами, Bridge и жизненный цикл |
| RC5 · план | Модульная архитектура, удобство настройки, IDN и ACME email |
| RC6 · план | Подписанные релизы, безопасность и комплексные испытания |
| 1.0 · цель | Первый стабильный выпуск после приёмки |

[Полный roadmap](docs/ROADMAP.md) · [Changelog](CHANGELOG.md)

## Документация

| Руководства | Технические материалы |
| :--- | :--- |
| [Установка и управление RC4](docs/RC4-OPERATIONS.md) | [Архитектура](docs/ARCHITECTURE.md) |
| [Надёжность и удаление](docs/rc4/RELIABILITY.md) | [Безопасность](docs/SECURITY.md) |
| [Обновление и откат](docs/DISTRIBUTION-UPDATES.md) | [Приёмка RC4](docs/rc4/ACCEPTANCE.md) |
| [Архивные инструкции](https://github.com/Lazarev33/twebproxy-manager/blob/4049dee7d0f9a0cc19da896d1ca9ccf4bb4abc9c/README.md) | [Тестирование](docs/TESTING.md) |

---

<div align="center">

**TWebProxy · Telegram WEB Proxy Manager**

[Releases](https://github.com/Lazarev33/twebproxy-manager/releases) · [Issues](https://github.com/Lazarev33/twebproxy-manager/issues) · [Roadmap](docs/ROADMAP.md)

</div>
