"""
Query Engine for RAG System
Handles natural language queries with hybrid search (vector + metadata filtering)
Integrates with Claude for intelligent responses
"""

import re
import logging
from typing import List, Dict, Any, Optional
import ipaddress

from .embeddings_manager import EmbeddingsManager
from .chromadb_manager import ChromaDBManager
from .claude_rag_interface import ClaudeRAGInterface

logger = logging.getLogger(__name__)


class QueryEngine:
    """
    Natural language query processing with hybrid search
    Combines vector similarity search with metadata filtering
    """

    def __init__(
        self,
        embeddings_manager: EmbeddingsManager,
        chromadb_manager: ChromaDBManager,
        claude_interface: ClaudeRAGInterface,
        top_k: int = 5,
        similarity_threshold: float = 0.7
    ):
        """
        Initialize query engine

        Args:
            embeddings_manager: Embeddings manager instance
            chromadb_manager: ChromaDB manager instance
            claude_interface: Claude RAG interface instance
            top_k: Number of results to retrieve
            similarity_threshold: Minimum similarity score (0-1)
        """
        self.embeddings_manager = embeddings_manager
        self.chromadb_manager = chromadb_manager
        self.claude_interface = claude_interface
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold

        logger.info("QueryEngine initialized")

    def query(
        self,
        user_question: str,
        device_filter: Optional[List[str]] = None,
        data_type_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute a natural language query against the RAG system

        Args:
            user_question: Natural language query
            device_filter: Optional list of device names to filter
            data_type_filter: Optional data type filter (e.g., "firewall_rule")

        Returns:
            Dict with answer, sources, metadata, and LLM used
        """
        logger.info(f"Processing query: {user_question}")

        # Extract structured data from query (IPs, ports, etc.)
        extracted_data = self._extract_query_metadata(user_question)

        # Perform hybrid search
        search_results = self._hybrid_search(
            query_text=user_question,
            extracted_data=extracted_data,
            device_filter=device_filter,
            data_type_filter=data_type_filter
        )

        # Build context from results
        context = self._build_context(search_results)

        # Generate answer using Claude
        answer_result = self.claude_interface.generate_answer(
            user_question=user_question,
            context=context
        )

        # Compile response
        response = {
            "answer": answer_result["answer"],
            "llm_used": answer_result["llm_used"],
            "sources": search_results["metadatas"][0] if search_results["metadatas"] else [],
            "num_sources": len(search_results["documents"][0]) if search_results["documents"] else 0,
            "extracted_metadata": extracted_data,
            "success": answer_result["success"]
        }

        logger.info(f"Query completed. Found {response['num_sources']} sources.")
        return response

    def _extract_query_metadata(self, query: str) -> Dict[str, Any]:
        """
        Extract structured data from natural language query

        Args:
            query: User's natural language query

        Returns:
            Dict with extracted IPs, ports, protocols, etc.
        """
        metadata = {
            "ip_addresses": [],
            "ip_ranges": [],
            "ports": [],
            "protocols": [],
            "actions": []
        }

        # Extract IP addresses and CIDR ranges
        ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}(?:/\d{1,2})?\b'
        ip_matches = re.findall(ip_pattern, query)

        for ip in ip_matches:
            try:
                # Validate IP/CIDR
                network = ipaddress.ip_network(ip, strict=False)
                if '/' in ip:
                    metadata["ip_ranges"].append(ip)
                else:
                    metadata["ip_addresses"].append(ip)
            except ValueError:
                pass

        # Extract port numbers
        port_patterns = [
            r'\bport\s+(\d{1,5})\b',
            r'\bports?\s+(\d{1,5})\b',
            r'\b(\d{1,5})/tcp\b',
            r'\b(\d{1,5})/udp\b',
        ]

        for pattern in port_patterns:
            ports = re.findall(pattern, query, re.IGNORECASE)
            for port in ports:
                if 1 <= int(port) <= 65535:
                    metadata["ports"].append(port)

        # Extract protocols
        protocol_keywords = ['tcp', 'udp', 'icmp', 'ip', 'http', 'https', 'ssh', 'ftp']
        query_lower = query.lower()
        for proto in protocol_keywords:
            if proto in query_lower:
                metadata["protocols"].append(proto)

        # Extract actions
        action_keywords = ['allow', 'deny', 'permit', 'drop', 'reject', 'accept']
        for action in action_keywords:
            if action in query_lower:
                metadata["actions"].append(action)

        # Remove duplicates
        for key in metadata:
            metadata[key] = list(set(metadata[key]))

        logger.debug(f"Extracted metadata: {metadata}")
        return metadata

    def _hybrid_search(
        self,
        query_text: str,
        extracted_data: Dict[str, Any],
        device_filter: Optional[List[str]] = None,
        data_type_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Perform hybrid search: vector similarity + metadata filtering

        Args:
            query_text: Original query text
            extracted_data: Extracted IPs, ports, etc.
            device_filter: Device name filter
            data_type_filter: Data type filter

        Returns:
            ChromaDB query results
        """
        # Generate query embedding
        query_embedding = self.embeddings_manager.embed_text(query_text)

        # Build metadata filter
        where_filter = {}

        if device_filter:
            # ChromaDB uses $in for list filtering
            if len(device_filter) == 1:
                where_filter["device_name"] = device_filter[0]
            else:
                where_filter["device_name"] = {"$in": device_filter}

        if data_type_filter:
            where_filter["data_type"] = data_type_filter

        # Perform vector search
        try:
            results = self.chromadb_manager.query(
                query_embeddings=[query_embedding.tolist()],
                n_results=self.top_k * 2,  # Get more for post-filtering
                where=where_filter if where_filter else None
            )

            # Post-filter by extracted metadata (IP, port matches)
            filtered_results = self._post_filter_results(results, extracted_data)

            logger.info(f"Hybrid search: {len(filtered_results['documents'][0])} results after filtering")
            return filtered_results

        except Exception as e:
            logger.error(f"Error in hybrid search: {e}")
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

    def _post_filter_results(
        self,
        results: Dict[str, Any],
        extracted_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Post-filter vector search results by exact metadata matches

        Args:
            results: Vector search results from ChromaDB
            extracted_data: Extracted IPs, ports, etc. from query

        Returns:
            Filtered results
        """
        if not results["metadatas"] or not results["metadatas"][0]:
            return results

        # If no specific IP/port filters, return as-is
        if not extracted_data["ip_addresses"] and not extracted_data["ip_ranges"] and not extracted_data["ports"]:
            return results

        # Score and filter results
        scored_results = []

        for idx, metadata in enumerate(results["metadatas"][0]):
            match_score = 0

            # Check IP address matches
            contained_ips = metadata.get("contains_ip_addresses", [])
            if isinstance(contained_ips, str):
                import json
                try:
                    contained_ips = json.loads(contained_ips)
                except:
                    contained_ips = [contained_ips] if contained_ips else []

            # Check for IP matches (including range matches)
            for query_ip in extracted_data["ip_addresses"] + extracted_data["ip_ranges"]:
                if self._ip_matches(query_ip, contained_ips):
                    match_score += 2

            # Check port matches
            contained_ports = metadata.get("contains_ports", [])
            if isinstance(contained_ports, str):
                import json
                try:
                    contained_ports = json.loads(contained_ports)
                except:
                    contained_ports = [contained_ports] if contained_ports else []

            for query_port in extracted_data["ports"]:
                if query_port in contained_ports or str(query_port) in contained_ports:
                    match_score += 1

            # Keep results with matches or high similarity
            distance = results["distances"][0][idx] if results["distances"] and results["distances"][0] else 1.0
            similarity = 1.0 - distance

            if match_score > 0 or similarity > self.similarity_threshold:
                scored_results.append({
                    "score": match_score + similarity,
                    "index": idx
                })

        # Sort by score and take top k
        scored_results.sort(key=lambda x: x["score"], reverse=True)
        top_indices = [r["index"] for r in scored_results[:self.top_k]]

        # Rebuild results with only top matches
        filtered = {
            "ids": [[results["ids"][0][i] for i in top_indices if i < len(results["ids"][0])]],
            "documents": [[results["documents"][0][i] for i in top_indices if i < len(results["documents"][0])]],
            "metadatas": [[results["metadatas"][0][i] for i in top_indices if i < len(results["metadatas"][0])]],
            "distances": [[results["distances"][0][i] for i in top_indices if i < len(results["distances"][0])]]
                          if results["distances"] and results["distances"][0] else [[]]
        }

        return filtered

    def _ip_matches(self, query_ip: str, contained_ips: List[str]) -> bool:
        """
        Check if query IP matches any contained IPs (including range matching)

        Args:
            query_ip: IP or CIDR from query
            contained_ips: List of IPs in document metadata

        Returns:
            True if match found
        """
        try:
            query_network = ipaddress.ip_network(query_ip, strict=False)

            for contained_ip in contained_ips:
                if not contained_ip:
                    continue

                try:
                    contained_network = ipaddress.ip_network(contained_ip, strict=False)

                    # Check if networks overlap
                    if query_network.overlaps(contained_network):
                        return True

                except ValueError:
                    # Direct string match fallback
                    if query_ip in contained_ip or contained_ip in query_ip:
                        return True

        except ValueError:
            pass

        return False

    def _build_context(self, search_results: Dict[str, Any]) -> str:
        """
        Build context string from search results for Claude

        Args:
            search_results: ChromaDB query results

        Returns:
            Formatted context string
        """
        if not search_results["documents"] or not search_results["documents"][0]:
            return "No relevant configuration data found."

        context_parts = []

        for idx, (doc, meta) in enumerate(zip(
            search_results["documents"][0],
            search_results["metadatas"][0]
        ), 1):
            device_name = meta.get("device_name", "Unknown")
            data_type = meta.get("data_type", "config")

            context_parts.append(f"[Source {idx}: {device_name} - {data_type}]")
            context_parts.append(doc)
            context_parts.append("")  # Blank line separator

        context = "\n".join(context_parts)

        logger.debug(f"Built context with {len(search_results['documents'][0])} sources, {len(context)} chars")
        return context

    def get_device_summary(self, device_name: str) -> Dict[str, Any]:
        """
        Get summary of indexed data for a specific device

        Args:
            device_name: Device name

        Returns:
            Summary dict
        """
        return self.chromadb_manager.get_device_summary(device_name)

    def list_devices(self) -> List[str]:
        """Get list of all indexed devices"""
        return self.chromadb_manager.get_all_devices()

    def get_stats(self) -> Dict[str, Any]:
        """Get RAG system statistics"""
        db_stats = self.chromadb_manager.get_stats()
        claude_status = self.claude_interface.get_status()

        return {
            "database": db_stats,
            "llm": claude_status,
            "query_engine": {
                "top_k": self.top_k,
                "similarity_threshold": self.similarity_threshold
            }
        }
