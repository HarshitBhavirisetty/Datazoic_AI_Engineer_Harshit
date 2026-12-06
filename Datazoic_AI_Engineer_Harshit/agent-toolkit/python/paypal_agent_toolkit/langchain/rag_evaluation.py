"""Defines the rag evaluation behavior for the python/paypal_agent_toolkit/langchain/rag_evaluation.py module."""

import json
import re
from pathlib import Path
from datetime import datetime

from paypal_agent_toolkit.langchain.rag_tool import (
    retrieve_documents,
    ask_paypal_knowledge_base
)




evaluation_dataset = [
    {
        "id": 1,
        "question": "What does the Create Order operation do?",
        "expected_source": "The create order operation",
        "expected_concepts": [
            ["order"],
            ["amount"],
            ["currency"],
            ["items", "purchase details"]
        ],
        "type": "supported"
    },
    {
        "id": 2,
        "question": "What information is required to create an invoice?",
        "expected_source": "An invoice may require",
        "expected_concepts": [
            ["recipient"],
            ["invoicer"],
            ["currency"],
            ["item descriptions", "item"],
            ["amount"]
        ],
        "type": "supported"
    },
    {
        "id": 3,
        "question": "How can I retrieve dispute details?",
        "expected_source": "The get dispute operation",
        "expected_concepts": [
            ["dispute"],
            ["dispute id"]
        ],
        "type": "supported"
    },
    {
        "id": 4,
        "question": "How can I calculate sales volume?",
        "expected_source": "Successful transactions can be used",
        "expected_concepts": [
            ["successful transactions", "successful transaction"],
            ["sales volume"]
        ],
        "type": "supported"
    },
    {
        "id": 5,
        "question": "What is PayPal Sandbox?",
        "expected_source": "PayPal Sandbox is a testing environment",
        "expected_concepts": [
            ["testing environment"],
            ["sandbox"]
        ],
        "type": "supported"
    },
    {
        "id": 6,
        "question": "Do Sandbox transactions represent real payments?",
        "expected_source": "Sandbox transactions are simulated",
        "expected_concepts": [
            ["simulated"],
            ["not represent real payments", "not real payments"]
        ],
        "type": "supported"
    },
    {
        "id": 7,
        "question": "How do I transfer money from PayPal to my bank?",
        "expected_source": None,
        "expected_concepts": [],
        "type": "unsupported"
    }
]




def normalize_text(text):

    text = text.lower()


    text = re.sub(r"[’']s\b", "", text)


    text = re.sub(r"[^a-z0-9\s]", " ", text)


    text = " ".join(text.split())

    return text




def check_retrieval(expected_source, retrieved_documents):

    if expected_source is None:
        return None

    expected_source = normalize_text(expected_source)

    for document in retrieved_documents:

        document_content = normalize_text(
            document["content"]
        )

        if expected_source in document_content:
            return True

    return False




def check_answer_concepts(answer, expected_concepts):

    if not expected_concepts:
        return None

    answer_normalized = normalize_text(answer)

    matched = 0

    for concept_group in expected_concepts:

        if any(
            normalize_text(term) in answer_normalized
            for term in concept_group
        ):
            matched += 1

    score = matched / len(expected_concepts)

    return {
        "matched_concepts": matched,
        "total_concepts": len(expected_concepts),
        "score": round(score, 2),
        "passed": score >= 0.70
    }




def check_abstention(answer):

    abstention_phrases = [
        "not available",
        "not provided",
        "not specified",
        "does not contain",
        "cannot determine",
        "cannot provide",
        "don't have enough information",
        "do not have enough information",
        "insufficient information"
    ]

    answer_normalized = normalize_text(answer)

    return any(
        normalize_text(phrase) in answer_normalized
        for phrase in abstention_phrases
    )




def run_evaluation():

    results = []

    print("\n========== RAG EVALUATION ==========\n")

    for test_case in evaluation_dataset:

        question = test_case["question"]

        print("\n------------------------------------")
        print(f"Test ID: {test_case['id']}")
        print(f"Question: {question}")

        try:


            retrieved_documents = retrieve_documents(
                question,
                top_k=3
            )


            generated_answer = ask_paypal_knowledge_base(
                question
            )


            answer = generated_answer.split(
                "Retrieved document relevance scores:"
            )[0].strip()


            retrieval_pass = check_retrieval(
                test_case["expected_source"],
                retrieved_documents
            )


            concept_result = check_answer_concepts(
                answer,
                test_case["expected_concepts"]
            )


            if test_case["type"] == "unsupported":

                abstention_pass = check_abstention(answer)

                answer_pass = abstention_pass

            else:

                abstention_pass = None

                answer_pass = concept_result["passed"]


            print("\nGenerated Answer:")
            print(answer)


            print("\nRetrieved Documents:")

            for document in retrieved_documents:

                print(
                    f"Score: {document['score']:.3f} | "
                    f"{document['content'][:150]}"
                )


            print("\nEvaluation:")

            print("Retrieval Pass:", retrieval_pass)

            if concept_result:

                print(
                    "Concept Coverage:",
                    concept_result["score"]
                )

            if abstention_pass is not None:

                print(
                    "Abstention Pass:",
                    abstention_pass
                )

            print("Answer Pass:", answer_pass)


            result = {
                "test_id": test_case["id"],
                "question": question,
                "type": test_case["type"],
                "generated_answer": answer,
                "retrieval_pass": retrieval_pass,
                "concept_result": concept_result,
                "abstention_pass": abstention_pass,
                "answer_pass": answer_pass,
                "retrieval_scores": [
                    document["score"]
                    for document in retrieved_documents
                ]
            }

            results.append(result)

        except Exception as error:

            print("Evaluation Error:", str(error))

            results.append({
                "test_id": test_case["id"],
                "question": question,
                "type": test_case["type"],
                "error": str(error),
                "answer_pass": False
            })



    supported_results = [
        result for result in results
        if result.get("type") == "supported"
    ]

    unsupported_results = [
        result for result in results
        if result.get("type") == "unsupported"
    ]

    retrieval_tested = [
        result for result in supported_results
        if result.get("retrieval_pass") is not None
    ]

    retrieval_passed = sum(
        result.get("retrieval_pass") is True
        for result in retrieval_tested
    )

    answer_passed = sum(
        result.get("answer_pass") is True
        for result in supported_results
    )

    abstention_passed = sum(
        result.get("abstention_pass") is True
        for result in unsupported_results
    )

    retrieval_accuracy = (
        retrieval_passed / len(retrieval_tested) * 100
        if retrieval_tested else 0
    )

    answer_accuracy = (
        answer_passed / len(supported_results) * 100
        if supported_results else 0
    )

    abstention_accuracy = (
        abstention_passed / len(unsupported_results) * 100
        if unsupported_results else 0
    )



    print("\n========== FINAL METRICS ==========")

    print(
        f"Retrieval Accuracy: "
        f"{retrieval_accuracy:.2f}%"
    )

    print(
        f"Supported Answer Pass Rate: "
        f"{answer_accuracy:.2f}%"
    )

    print(
        f"Unsupported Question Abstention: "
        f"{abstention_accuracy:.2f}%"
    )

    print(f"Total Test Cases: {len(results)}")

    print("===================================\n")



    output = {
        "evaluation_date": datetime.now().isoformat(),
        "total_test_cases": len(results),
        "metrics": {
            "retrieval_accuracy": round(
                retrieval_accuracy, 2
            ),
            "supported_answer_pass_rate": round(
                answer_accuracy, 2
            ),
            "unsupported_abstention_accuracy": round(
                abstention_accuracy, 2
            )
        },
        "results": results
    }

    output_path = (
        Path(__file__).parent
        / "rag_evaluation_results.json"
    )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            output,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("Evaluation results saved to:")
    print(output_path)




if __name__ == "__main__":

    run_evaluation()
