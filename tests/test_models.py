from src.models import ScanResult
from src.models import ScanResult, Finding

def test_scan_result_varsayilan_degerler():
    sonuc = ScanResult(filename="testYapiyoruz.txt")
    assert sonuc.risk_score == 0
    assert sonuc.decision == "ALLOW"
    assert sonuc.ml_prediction is None

def test_findings_listeleri_birbirinden_bagimsiz():
    sonuc1 = ScanResult(filename="Bubiir.txt")
    sonuc2 = ScanResult(filename="Buikii.txt")

    bulgu = Finding(
        rule_id="R001",
        rule_name="E-posta Adresi Tespiti",
        finding_type="EMAIL",
        finding_count=2,
        severity="MEDIUM",
        reason="Belgede 2 adet e-posta adresi tespit edildi."
    )
    
    sonuc1.findings.append(bulgu)

    assert len(sonuc1.findings) == 1 #Assert - Doğru olması gereken bir ifade şeklinde çalışır
    assert len(sonuc2.findings) == 0