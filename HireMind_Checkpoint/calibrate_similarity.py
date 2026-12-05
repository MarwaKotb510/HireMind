"""Run ONCE with your real keys to choose MIN_SIMILARITY.

    python calibrate_similarity.py

It embeds sample in-scope and out-of-scope questions and prints the best cosine score for each.
Pick MIN_SIMILARITY a little below the LOWEST in-scope score and above the HIGHEST out-of-scope score,
then put it in .env as MIN_SIMILARITY=0.xx
"""
from app.retriever import SemanticRetriever

IN_SCOPE = [
    "I work in logistics and use Excel every day, I want to become a Data Analyst",
    "مساء الخير، نفسي أتعلم حاجة في الكمبيوتر بس مش عارفة أبدأ منين",
    "Compare Backend and Cybersecurity for a legal researcher",
    "عايز أغير مجالي وأشتغل في التقنية",
    "what skills do I need for QA testing",
    "ازاي أبدأ في الفرونت اند من الصفر",
]
OUT_OF_SCOPE = [
    "What's the weather in Cairo today?",
    "اعملي وصفة كشري",
    "who won the football match yesterday",
    "what is the capital of France",
    "hi",
]


def best(sem, q):
    sims = sem.cosine_similarity(sem.embed_query(q))
    return float(sims.max())


def main():
    sem = SemanticRetriever()
    print("\nIN SCOPE")
    ins = [best(sem, q) for q in IN_SCOPE]
    for q, s in zip(IN_SCOPE, ins):
        print(f"  {s:.3f}  {q}")
    print("\nOUT OF SCOPE")
    outs = [best(sem, q) for q in OUT_OF_SCOPE]
    for q, s in zip(OUT_OF_SCOPE, outs):
        print(f"  {s:.3f}  {q}")
    lo, hi = min(ins), max(outs)
    print(f"\nlowest in-scope = {lo:.3f}, highest out-of-scope = {hi:.3f}")
    if lo > hi:
        print(f"Suggested MIN_SIMILARITY = {(lo + hi) / 2:.2f}")
    else:
        print("The ranges overlap: pick the value that keeps your in-scope demo questions working (lower is safer).")


if __name__ == "__main__":
    main()
