import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tool"))
from nsi_tool.assess import run
def test_gambia():
    t = run(os.path.join(os.path.dirname(__file__), "..", "examples", "gambia_energy_storage.json"))
    assert "Catalyst Action Plan" in t and "F3" in t
if __name__ == "__main__": test_gambia(); print("ok")
