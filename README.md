<div align="center">

# TWebProxy

**Telegram WEB Proxy Manager**

Один домен. Собственный HTTPS-сайт. Управляемый Telegram-прокси.

![Source](https://img.shields.io/badge/main-0.2.25--beta-64748b?style=flat-square)
![Next](https://img.shields.io/badge/RC2-field%20tested-0ea5e9?style=flat-square)
![Linux](https://img.shields.io/badge/Linux-Debian%20%2F%20Ubuntu-f59e0b?style=flat-square)
![Self hosted](https://img.shields.io/badge/self--hosted-✓-16a34a?style=flat-square)

[Возможности](#возможности) · [Архитектура](#архитектура) · [Установка](#установка) · [Документация](#документация) · [Разработка RC2](https://github.com/Lazarev33/twebproxy-manager/pull/1)

</div>

---

> [!IMPORTANT]
> **11 декабря 2026 — RC2 одобрен владельцем для публикации после пользовательской проверки SSH Bridge.** Финальный код пока хранится в проверенном локальном дистрибутиве; в этой ветке всё ещё **v0.2.25-beta**. Не устанавливайте старый код в расчёте на поддержку SSH-транспорта. [Ход интеграции](https://github.com/Lazarev33/twebproxy-manager/pull/1).

TWebProxy — менеджер нативного Telegram WEB Proxy для собственного Linux VPS. Он объединяет официальный `tproxy-server`, stock MTProxy, Caddy или Nginx и управление через терминальное меню на русском и английском языках. Это не VPN общего назначения: маршрутизируется только трафик прокси.

## Возможности

| Компонент | Что делает |
| :--- | :--- |
| Быстрая настройка | Домен, HTTPS, сайт и профиль подключения |
| Local | Прокси на одном VPS |
| Bridge | Автоматическое управление двумя VPS с WireGuard в опубликованном коде |
| Управление | Инстансы, профили, сертификаты и диагностика |
| Сайт | Встроенная страница или собственный сайт |
| Сетевые настройки | STOCK по умолчанию, экспериментальные режимы по явному согласию |

В RC2 добавлены SSH TCP Forwarding, управляемое переключение транспорта, новый официальный relay и согласованная миграция Bridge. Владелец подтвердил работу Telegram и быструю загрузку видео через SSH. Это пока отдельный результат полевой проверки, а не утверждение о совместимости всех Android/iOS-устройств.

## Архитектура

```mermaid
flowchart LR
    Client["Telegram"] -->|"HTTPS / WSS"| Front["Entry: Caddy / Nginx"]
    Browser["Браузер"] --> Front
    Front --> Site["Сайт"]
    Front --> Relay["tproxy-server"]
    Relay -->|"Local"| Local["stock MTProxy"]
    Relay -->|"Bridge"| WG["WireGuard"]
    WG --> Remote["Exit: stock MTProxy"]
    Local --> DC["Telegram DC"]
    Remote --> DC
```

Клиент использует один URL на Entry. Backend не предназначен для публичного доступа. В новом RC2 к WireGuard добавляется отдельный SSH-транспорт; публичная схема подключения клиента не меняется.

## Установка

Для локального режима — Debian 12+ или Ubuntu 22.04+, x86_64, systemd, root, публичный IPv4 и DNS домена. Bridge проверялся в более узкой матрице Ubuntu; перед установкой ознакомьтесь с требованиями.

Получайте полное дерево исходников, а не один отдельно скачанный Bash-файл. Эта ветка остаётся beta. [Инструкция для опубликованной версии](docs/SETUP.md) · [Обновление и откат](docs/UPDATES.md).

## Документация

| Раздел | Содержание |
| :--- | :--- |
| [Setup](docs/SETUP.md) | Установка и начальная настройка |
| [Architecture](docs/ARCHITECTURE.md) | Компоненты и границы доверия |
| [Bridge](docs/bridge-gate3/OPERATIONS.md) | Управление зарубежной нодой |
| [Security](docs/SECURITY.md) | Защита ключей и изоляция |
| [Updates](docs/UPDATES.md) | Проверка дистрибутива и rollback |
| [Testing](docs/TESTING.md) | Проверки и их ограничения |
| [Roadmap RC2](https://github.com/Lazarev33/twebproxy-manager/blob/release-prep/v0.2.26-beta/docs/ROADMAP.md) | Текущая разработка |
| [Changelog](CHANGELOG.md) | История изменений |
| [Прежнее README и FAQ](https://github.com/Lazarev33/twebproxy-manager/blob/4049dee7d0f9a0cc19da896d1ca9ccf4bb4abc9c/README.md) | Сохранённые инструкции старой версии |

---

<div align="center">

**Self-hosted · Native Telegram WEB Proxy · Linux**

Без обещаний универсальной доступности в любой сети.

</div>
