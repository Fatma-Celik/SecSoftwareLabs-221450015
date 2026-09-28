# SecSoftwareLabs-221450015

# Week 02 - Python Log Parser

## Amaç
Verilen `auth.log` dosyasındaki kayıtları okuyarak verileri (timestamp, user, src_ip, status) ayrıştıran, toplam SUCCESS/FAILED durumlarını hesaplayan ve en fazla başarısız giriş yapan IP adresini bulan bir Python uygulamasıdır.

## Gereksinimler
Python 3.11+

## Çalıştırma
python week02/week02_log_parser.py

## Örnek Çıktı
Status counts: {'SUCCESS': 25, 'FAILED': 12}
Top failed IP: ('192.168.1.25', 6)
