"""Defines the tool registry behavior for the python/paypal_agent_toolkit/langchain/tool_registry.py module."""

import re
from typing import List, Optional

import faiss
from sentence_transformers import SentenceTransformer


class ToolRegistry:
    """
    Searchable registry of executable LangChain tools.

    Discovery methods:
    1. Category matching
    2. Category synonym matching
    3. Action matching
    4. Tool name matching
    5. Exact method-token priority
    6. Relevance scoring
    7. Semantic search using Sentence Transformers and FAISS
    """





    CATEGORY_KEYWORDS = {
        "orders": ["order", "payment", "checkout"],
        "invoices": ["invoice", "invoices", "billing", "bill"],
        "disputes": ["dispute", "disputes", "claim"],
        "transactions": ["transaction", "transactions"],
        "insights": ["sales", "volume", "revenue", "analytics"],
        "shipments": ["shipment", "tracking", "delivery"],
        "products": ["product", "products"],
        "subscriptions": ["subscription", "subscriptions", "plan"],
    }

    CATEGORY_SYNONYMS = {
        "orders": [
            "purchase",
            "purchases",
            "checkout",
            "buying",
        ],
        "invoices": [
            "billing",
            "bill",
            "bills",
            "payment request",
            "payment requests",
        ],
        "disputes": [
            "complaint",
            "complaints",
            "chargeback",
            "chargebacks",
            "customer complaint",
            "customer complaints",
            "customer issue",
            "customer issues",
            "refund dispute",
            "refund disputes",
        ],
        "transactions": [
            "payment history",
            "money received",
            "money sent",
            "financial activity",
        ],
        "insights": [
            "business metrics",
            "business performance",
            "sales performance",
            "business analytics",
        ],
        "shipments": [
            "delivery status",
            "parcel tracking",
            "package tracking",
        ],
        "products": [
            "catalog",
            "items for sale",
        ],
        "subscriptions": [
            "recurring payments",
            "recurring billing",
            "membership plans",
        ],
    }





    ACTION_KEYWORDS = {
        "create": ["create", "make", "generate"],
        "get": ["get", "check", "show", "find", "view", "status"],
        "list": ["list", "all", "open"],
        "send": ["send", "dispatch"],
        "cancel": ["cancel", "stop"],
        "delete": ["delete", "remove"],
        "capture": ["capture", "complete"],
        "report": ["report", "total", "volume", "sales"],
    }

    ACTION_METHODS = {
        "create": ["create", "generate"],
        "get": ["get", "show", "search"],
        "list": ["list"],
        "send": ["send"],
        "cancel": ["cancel"],
        "delete": ["delete"],
        "capture": ["pay", "capture"],
        "report": ["get", "list"],
    }





    METHOD_CATEGORIES = {
        "orders": ["order"],
        "invoices": ["invoice", "recurring_series"],
        "disputes": ["dispute"],
        "transactions": ["transaction"],
        "insights": ["merchant_insights"],
        "shipments": ["shipment"],
        "products": ["product"],
        "subscriptions": ["subscription"],
    }

    DISCOVERY_KEYWORDS = {
        "tool",
        "tools",
        "api",
        "apis",
        "capability",
        "capabilities",
        "available",
        "discover",
    }

    STOP_WORDS = {
        "a", "an", "the", "my", "me", "what", "was",
        "is", "are", "for", "of", "to", "from", "please",
        "and", "on", "in", "with", "how", "i", "want",
        "would", "like", "existing", "paypal",
    }





    def __init__(self, tools: List):

        self.tools = tools
        self.registry = []

        self._build_registry()
        self._build_semantic_index()





    def _get_category(self, method: str) -> str:

        for category, keywords in self.METHOD_CATEGORIES.items():

            if any(keyword in method for keyword in keywords):
                return category

        return "other"

    def _identify_categories(self, query: str) -> set:

        query_lower = query.lower()
        query_tokens = self._tokenize(query)

        matching_categories = set()


        for category, keywords in self.CATEGORY_KEYWORDS.items():

            if query_tokens.intersection(keywords):
                matching_categories.add(category)


        for category, synonyms in self.CATEGORY_SYNONYMS.items():

            for synonym in synonyms:

                if synonym in query_lower:
                    matching_categories.add(category)
                    break

        return matching_categories





    def _build_registry(self):
        """Register available executable tools."""

        for tool in self.tools:

            method = tool.method.lower()

            self.registry.append({
                "name": tool.name,
                "method": method,
                "description": tool.description,
                "category": self._get_category(method),
                "tool": tool,
            })





    def _tokenize(self, text: str) -> set:

        tokens = set(
            re.findall(r"[a-z0-9]+", text.lower())
        )

        return tokens - self.STOP_WORDS





    def _build_semantic_index(self):
        """
        Create embeddings for all registered tools
        and store them in a FAISS vector index.
        """

        print("Loading semantic search model...")

        self.embedding_model = SentenceTransformer(
            "sentence-transformers/all-MiniLM-L6-v2"
        )

        self.semantic_documents = []

        for item in self.registry:

            category_aliases = self.CATEGORY_SYNONYMS.get(
                item["category"], []
            )

            document = (
                f"Tool name: {item['name']}. "
                f"Category: {item['category']}. "
                f"Related terms: {', '.join(category_aliases)}. "
                f"API method: {item['method']}. "
                f"Description: {item['description']}"
            )

            self.semantic_documents.append(document)

        if not self.semantic_documents:

            self.semantic_index = None

            print("No tools available for semantic indexing.")

            return

        embeddings = self.embedding_model.encode(
            self.semantic_documents,
            convert_to_numpy=True,
            normalize_embeddings=True,
        ).astype("float32")

        self.semantic_index = faiss.IndexFlatIP(
            embeddings.shape[1]
        )

        self.semantic_index.add(embeddings)

        print("Semantic tool index created successfully.")

        print(
            f"Total tools indexed semantically: "
            f"{self.semantic_index.ntotal}"
        )





    def _semantic_search(
        self,
        query: str,
        top_k: int = 5,
        category: Optional[str] = None,
    ) -> List:
        """
        Retrieve relevant tools using vector similarity.
        """

        if self.semantic_index is None:
            return []

        query_embedding = self.embedding_model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True,
        ).astype("float32")

        scores, indices = self.semantic_index.search(
            query_embedding,
            len(self.registry),
        )

        results = []

        for score, index in zip(scores[0], indices[0]):

            if index == -1:
                continue

            if score < 0.20:
                continue

            item = self.registry[index]

            if category and item["category"] != category.lower():
                continue

            results.append(item["tool"])

            if len(results) >= top_k:
                break

        return results





    def _method_match_score(
        self,
        method: str,
        query_tokens: set,
    ) -> int:
        """
        Prioritize methods whose complete token set
        matches the meaningful query tokens.

        Example:
        Query: Create an invoice for $50

        create_invoice:
            tokens = {create, invoice}

        create_invoice_benchmark_0016:
            tokens = {create, invoice, benchmark, 0016}

        The real method receives the exact-match bonus.
        """

        method_tokens = self._tokenize(method)

        if not method_tokens:
            return 0



        if method_tokens.issubset(query_tokens):
            return 20


        matched_tokens = method_tokens.intersection(
            query_tokens
        )

        return len(matched_tokens) * 2





    def search(
        self,
        query: str,
        top_k: int = 5,
        category: Optional[str] = None,
    ) -> List:
        """
        Search for relevant executable tools.

        Discovery queries return matching category tools.
        Execution queries apply action-based filtering.
        Exact method matches receive additional priority.
        Semantic search handles queries without keyword matches.
        """

        query_tokens = self._tokenize(query)


        matching_categories = self._identify_categories(query)


        is_discovery_query = bool(
            query_tokens.intersection(
                self.DISCOVERY_KEYWORDS
            )
        )


        matching_actions = set()

        for action, keywords in self.ACTION_KEYWORDS.items():

            if query_tokens.intersection(keywords):
                matching_actions.add(action)


        if "report" in matching_actions:

            matching_categories.update({
                "insights",
                "transactions",
            })


        allowed_prefixes = set()

        for action in matching_actions:

            allowed_prefixes.update(
                self.ACTION_METHODS.get(action, [])
            )


        if is_discovery_query and not matching_categories:

            print("Using semantic search for tool discovery.")

            return self._semantic_search(
                query=query,
                top_k=top_k,
                category=category,
            )

        results = []


        for item in self.registry:

            tool = item["tool"]
            method = item["method"]
            tool_category = item["category"]


            if category and tool_category != category.lower():
                continue


            if matching_categories:

                if tool_category not in matching_categories:
                    continue


            if not is_discovery_query and allowed_prefixes:

                if not any(
                    method.startswith(prefix)
                    for prefix in allowed_prefixes
                ):
                    continue


            if "report" in matching_actions:

                if tool_category not in [
                    "insights",
                    "transactions",
                ]:
                    continue

            score = 0


            if tool_category in matching_categories:
                score += 5


            if not is_discovery_query and allowed_prefixes:

                if any(
                    method.startswith(prefix)
                    for prefix in allowed_prefixes
                ):
                    score += 5


            score += self._method_match_score(
                method,
                query_tokens,
            )


            name_tokens = self._tokenize(item["name"])

            score += (
                len(query_tokens.intersection(name_tokens)) * 3
            )


            description_tokens = self._tokenize(
                item["description"]
            )

            score += len(
                query_tokens.intersection(
                    description_tokens
                )
            )

            if score > 0:
                results.append((score, tool, method))




        results.sort(
            key=lambda result: (
                -result[0],
                len(result[2]),
                result[2],
            )
        )


        if results:

            return [
                tool
                for score, tool, method in results[:top_k]
            ]


        print(
            "No keyword matches found. "
            "Trying semantic search..."
        )

        return self._semantic_search(
            query=query,
            top_k=top_k,
            category=category,
        )





    def list_tools(self) -> List[dict]:
        """Return registered tool metadata."""

        return [
            {
                "name": item["name"],
                "method": item["method"],
                "category": item["category"],
                "description": item["description"],
            }
            for item in self.registry
        ]

    def count(self) -> int:
        """Return total registered tools."""

        return len(self.registry)
