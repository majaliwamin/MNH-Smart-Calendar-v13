"""Tests for CRARA's autonomous synthetic research data and correlation service."""
import math
import pytest
from scipy import stats

from app.class_rep import simulation
from app.class_rep.math_engine import inference, solve


class FakeMemory:
    def __init__(self):
        self.saved = {}
    def save_simulated_dataset(self, user_id, conversation_id, dataset):
        self.saved[(user_id, conversation_id)] = dataset
    def get_simulated_dataset(self, user_id, conversation_id):
        return self.saved.get((user_id, conversation_id))


def test_generation_creates_unique_labeled_participants_and_requested_size():
    dataset = simulation.generate_dataset(
        "Generate simulated data for 20 pregnant women and calculate correlation",
        user_id="u1", conversation_id="c1",
    )
    assert dataset["simulated"] is True
    assert dataset["n_requested"] == 20
    assert len(dataset["participants"]) == 20
    assert [row["Participant"] for row in dataset["participants"]] == [f"P{i:02d}" for i in range(1, 21)]
    assert dataset["variables"] == ["maternal_age", "birth_weight"]
    assert "not collected from real people" in dataset["description"]


def test_seed_reproduces_same_synthetic_values():
    prompt = "Generate simulated data for 20 participants, seed=1234"
    a = simulation.generate_dataset(prompt, user_id="u", conversation_id="c")
    b = simulation.generate_dataset(prompt, user_id="u", conversation_id="c")
    assert a["participants"] == b["participants"]


def test_pearson_and_spearman_are_scipy_verified_and_manual_pearson_agrees():
    dataset = simulation.generate_dataset("Generate simulated data for 20 participants, seed=42", user_id="u", conversation_id="c")
    result = simulation.analyse_correlation(dataset)
    assert result["n"] == 20
    assert result["df"] == 18
    assert result["pearson"] == pytest.approx(stats.pearsonr(result["x"], result["y"]).statistic)
    assert result["pearson_p"] == pytest.approx(stats.pearsonr(result["x"], result["y"]).pvalue)
    assert result["spearman"] == pytest.approx(stats.spearmanr(result["x"], result["y"]).statistic)
    assert result["spearman_p"] == pytest.approx(stats.spearmanr(result["x"], result["y"]).pvalue)
    assert result["pearson_manual"] == pytest.approx(result["pearson"], abs=1e-12)


def test_spearman_uses_average_ranks_when_ties_are_present():
    dataset = {
        "variables": ["maternal_age", "birth_weight"],
        "columns": {"maternal_age": [20, 20, 22, 24, 24], "birth_weight": [2.1, 2.1, 3.0, 3.0, 3.8]},
    }
    result = simulation.analyse_correlation(dataset)
    assert result["has_ties"] is True
    assert result["rank_x"] if "rank_x" in result else result["rank_rows"]
    assert result["spearman"] == pytest.approx(stats.pearsonr(
        stats.rankdata(dataset["columns"]["maternal_age"], method="average"),
        stats.rankdata(dataset["columns"]["birth_weight"], method="average"),
    ).statistic)


def test_missing_pairs_are_excluded_and_original_participant_ids_are_retained():
    dataset = simulation.generate_dataset("Generate simulated data for 20 participants, seed=5, 10% missing", user_id="u", conversation_id="c")
    result = simulation.analyse_correlation(dataset)
    assert result["n"] < 20
    assert len(result["pearson_rows"]) == result["n"]
    assert all(row["id"].startswith("P") for row in result["pearson_rows"])


def test_zero_variance_and_insufficient_complete_pairs_fail_clearly():
    with pytest.raises(ValueError, match="zero variance"):
        simulation.analyse_correlation({"variables":["maternal_age","birth_weight"],
            "columns":{"maternal_age":[20,20,20],"birth_weight":[2,3,4]}})
    with pytest.raises(ValueError, match="three complete"):
        simulation.analyse_correlation({"variables":["maternal_age","birth_weight"],
            "columns":{"maternal_age":[20,None,22],"birth_weight":[2,None,3]}})


def test_conversation_dataset_is_reused_for_correlation_followup():
    store = FakeMemory()
    first, _ = simulation.handle_turn("Generate simulated data for 20 participants", user_id="u", conversation_id="c", memory_module=store)
    assert first and "SIMULATED DATA" in first
    dataset_before = store.get_simulated_dataset("u", "c")
    second, context = simulation.handle_turn("Calculate Pearson and Spearman correlation", user_id="u", conversation_id="c", memory_module=store)
    assert second and "Comparison of results" in second
    assert store.get_simulated_dataset("u", "c") == dataset_before
    assert "ACTIVE SIMULATED DATASET" in context
    assert store.get_simulated_dataset("other-user", "c") is None


def test_categorical_and_count_variables_are_supported():
    dataset = simulation.generate_dataset(
        "Generate simulated data for 25 pregnant women with maternal age, birth weight, parity, hypertension and mode of delivery",
        user_id="u", conversation_id="c",
    )
    assert len(dataset["participants"]) == 25
    assert "parity" in dataset["columns"]
    assert "hypertension" in dataset["columns"]
    assert "delivery_mode" in dataset["columns"]
    assert set(dataset["columns"]["hypertension"]) <= {"Yes", "No"}


def test_assistant_orchestration_routes_generation_to_simulation(monkeypatch):
    from app.class_rep import assistant
    seen = {}
    def fake_handle(message, *, user_id, conversation_id, memory_module):
        seen.update(message=message, user_id=user_id, conversation_id=conversation_id)
        return "# SIMULATED DATA — NOT REAL PATIENT RECORDS", "saved dataset context"
    monkeypatch.setattr(assistant.simulation, "handle_turn", fake_handle)
    answer, provider, model, updated = assistant.reply(
        "Generate simulated data for 20 participants", [], owner_id="account-1", conversation_id="conversation-1"
    )
    assert "SIMULATED DATA" in answer
    assert provider == "deterministic-simulation"
    assert model == "numpy-scipy-simulation-v1"
    assert updated is None
    assert seen == {"message": "Generate simulated data for 20 participants", "user_id": "account-1", "conversation_id": "conversation-1"}


def test_fisher_exact_and_shapiro_wilk_are_available_through_engine():
    fisher = solve("Run Fisher's exact test for [[1,9],[11,3]].")
    assert fisher is not None and fisher.operation == "fisher_exact"
    expected = stats.fisher_exact([[1, 9], [11, 3]])
    assert fisher.values["odds_ratio"] == pytest.approx(expected.statistic)
    assert fisher.values["p_value"] == pytest.approx(expected.pvalue)
    normal = solve("Perform a Shapiro-Wilk normality test on [2, 3, 4, 5, 6, 7, 8, 9].")
    assert normal is not None and normal.operation == "normality_test"
    shapiro = stats.shapiro([2, 3, 4, 5, 6, 7, 8, 9])
    assert normal.values["w_statistic"] == pytest.approx(shapiro.statistic)
    assert normal.values["p_value"] == pytest.approx(shapiro.pvalue)
    invalid = inference.fisher_exact([[1, 2, 3], [4, 5, 6]])
    assert invalid.status == "blocked"
    too_small = inference.normality_test([1, 2])
    assert too_small.status == "blocked"


def test_exact_acceptance_prompt_returns_twenty_rows_and_full_comparison():
    store = FakeMemory()
    prompt = "Generate simulated data of 20 participants and let us calculate the correlation using both Spearman and Pearson."
    answer, context = simulation.handle_turn(prompt, user_id="student-1", conversation_id="acceptance-1", memory_module=store)
    saved = store.get_simulated_dataset("student-1", "acceptance-1")
    assert saved["n_requested"] == 20
    assert len(saved["participants"]) == 20
    assert "SIMULATED DATA — NOT REAL PATIENT RECORDS" in answer
    assert "| P20 |" in answer
    assert "Pearson correlation: formula and complete calculation" in answer
    assert "Spearman rank correlation: formula and complete calculation" in answer
    assert "Comparison of results" in answer
    assert "correlation matrix" in answer
    assert "p-value" in answer
    assert "95% confidence interval" in answer
    assert (chr(96)*3+"chart") in answer
    assert "ACTIVE SIMULATED DATASET" in context


def test_conceptual_followup_is_not_replaced_by_a_full_report():
    store = FakeMemory()
    simulation.handle_turn("Generate simulated data for 20 participants", user_id="u", conversation_id="c", memory_module=store)
    answer, context = simulation.handle_turn(
        "Why are Pearson and Spearman coefficients slightly different?",
        user_id="u", conversation_id="c", memory_module=store,
    )
    assert answer is None
    assert "verified_correlation_results" in context
