"""Projedeki tüm modüllerin ortak kullandığı veri yapıları."""
from dataclasses import dataclass, field 
from datetime import datetime

@dataclass
class Document:
    """Belge içeriğini veriri bize"""
    filename: str
    file_type: str
    text: str
    size: int

@dataclass
class Finding:
    """Bir tespit kuralının bir belgedeki sonucunu verir bize"""
    rule_id: str #R001, R002 olarak adlandırlaım
    rule_name: str
    finding_type: str
    finding_count: int
    severity: str
    reason: str = "" # gerekçe; hassas verinin kendisini içermez

@dataclass
class ScanResult:
    """Tarama sonuçlarını verir bize"""
    filename: str #İçeriği tamamen verirsek hassas veri sızabilir. O yüzden sadece adını veriyoruz.
    findings: list[Finding] = field(default_factory=list) #Tespit ettiklerimizin liste halinde verilmesi
    risk_score: int = 0 #0-100 arası bir değer. 0 en güvenli, 100 en riskli
    risk_level: str = "LOW" #Low, Medium, High
    ml_prediction: str | None = None #Safe ya da Sensitive
    decision: str = "ALLOW" #Allow, Review, Quarantine
    decision_reason: str = "" #Karar gerekçesi; hassas verinin kendisini içermez
    scanned_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

