from src.models import ScanResult

def test_scan_result_varsayilan_degerler():
    sonuc = ScanResult(filename="testYapiyoruz.txt")
    assert sonuc.risk_score == 0
    assert sonuc.decision == "ALLOW"
    assert sonuc.ml_prediction is None
    