"""
Claude RAG Interface
Integrates Claude Opus 4.5 for intelligent RAG query responses
Handles fallback to Ollama for offline capability
"""

import logging
import os
from typing import Dict, List, Any, Optional
import requests
import json

try:
    from anthropic import Anthropic
except ImportError:
    raise ImportError("anthropic not installed. Run: pip install anthropic")

logger = logging.getLogger(__name__)


class ClaudeRAGInterface:
    """
    Manages Claude Opus 4.5 integration for RAG queries
    Provides fallback to Ollama for offline operation
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "claude-opus-4-5-20251101",
        max_tokens: int = 4096,
        temperature: float = 0.0,
        ollama_url: str = "http://192.168.178.154:11434",
        fallback_to_ollama: bool = True,
        use_deepseek: bool = False,
        deepseek_api_key: Optional[str] = None,
        deepseek_base_url: str = "https://api.deepseek.com/v1",
        deepseek_model: str = "deepseek-chat"
    ):
        """
        Initialize RAG LLM interface

        Args:
            api_key: Anthropic API key (from env if not provided)
            model: Claude model ID
            max_tokens: Maximum response tokens
            temperature: Response randomness (0.0 for deterministic)
            ollama_url: Ollama server URL for fallback
            fallback_to_ollama: Enable automatic fallback to Ollama
            use_deepseek: Use DeepSeek instead of Claude as primary LLM
            deepseek_api_key: DeepSeek API key
            deepseek_base_url: DeepSeek API base URL
            deepseek_model: DeepSeek model name
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.ollama_url = ollama_url
        self.fallback_to_ollama = fallback_to_ollama

        # DeepSeek configuration
        self.use_deepseek = use_deepseek
        self.deepseek_api_key = deepseek_api_key
        self.deepseek_base_url = deepseek_base_url
        self.deepseek_model = deepseek_model
        self.deepseek_available = False

        # Initialize DeepSeek if requested
        if self.use_deepseek and self.deepseek_api_key:
            # Mark as available if API key is provided
            # Actual connection will be tested on first use
            self.deepseek_available = True
            logger.info(f"DeepSeek API initialized with key: {self.deepseek_api_key[:10]}...")

        # Initialize Claude client
        if not self.use_deepseek and self.api_key:
            try:
                self.client = Anthropic(api_key=self.api_key)
                self.claude_available = True
                logger.info(f"Claude Opus 4.5 initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize Claude: {e}")
                self.client = None
                self.claude_available = False
        else:
            if not self.use_deepseek:
                logger.warning("No Anthropic API key found. Claude will be unavailable.")
            self.client = None
            self.claude_available = False

        # Check Ollama availability
        self.ollama_available = self._check_ollama()

    def _check_ollama(self) -> bool:
        """Check if Ollama is available"""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=2)
            if response.status_code == 200:
                logger.info("Ollama is available for fallback")
                return True
        except Exception:
            pass

        logger.warning("Ollama is not available")
        return False

    def generate_answer(
        self,
        user_question: str,
        context: str,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate an answer using DeepSeek, Claude, or Ollama fallback

        Args:
            user_question: User's natural language query
            context: Retrieved context from vector search
            system_prompt: Optional system prompt override

        Returns:
            Dict with answer, llm_used, and success status
        """
        # Try DeepSeek first if enabled
        if self.use_deepseek and self.deepseek_available:
            try:
                answer = self._query_deepseek(user_question, context, system_prompt)
                return {
                    "answer": answer,
                    "llm_used": "DeepSeek",
                    "success": True
                }
            except Exception as e:
                logger.error(f"DeepSeek query failed: {e}")
                # Continue to fallback options

        # Try Claude if not using DeepSeek
        if not self.use_deepseek and self.claude_available:
            try:
                answer = self._query_claude(user_question, context, system_prompt)
                return {
                    "answer": answer,
                    "llm_used": "Claude Opus 4.5",
                    "success": True
                }
            except Exception as e:
                logger.error(f"Claude query failed: {e}")
                if not self.fallback_to_ollama:
                    return {
                        "answer": f"Error querying Claude: {str(e)}",
                        "llm_used": "None",
                        "success": False
                    }

        # Fallback to Ollama
        if self.fallback_to_ollama and self.ollama_available:
            try:
                answer = self._query_ollama(user_question, context, system_prompt)
                return {
                    "answer": answer,
                    "llm_used": "Ollama (deepseek-coder:6.7b)",
                    "success": True
                }
            except Exception as e:
                logger.error(f"Ollama query failed: {e}")

        # No LLM available - return context only
        return {
            "answer": self._format_raw_context(context),
            "llm_used": "None (raw context)",
            "success": True
        }

    def _query_claude(
        self,
        question: str,
        context: str,
        system_prompt: Optional[str] = None
    ) -> str:
        """Query Claude Opus 4.5"""
        if not self.client:
            raise Exception("Claude client not initialized")

        # Default system prompt for firewall queries
        if system_prompt is None:
            system_prompt = """You are a network security expert analyzing firewall configurations and network device data.

Your task is to analyze the provided context and answer the user's question accurately and concisely.

Guidelines:
1. For firewall rule queries, format results as clear tables
2. Match IP ranges properly (e.g., 10.10.10.0/24 includes all IPs from 10.10.10.0 to 10.10.10.255)
3. Include "any" or "0.0.0.0/0" rules that would match the query
4. Be precise about source/destination and port/protocol details
5. Cite the device name for each rule
6. If no matching rules found, say so clearly"""

        # Build prompt
        prompt = f"""RETRIEVED CONTEXT FROM DEVICE CONFIGURATIONS:
{context}

USER QUESTION: {question}

Provide a clear, accurate answer based on the context above."""

        try:
            # Call Claude API
            message = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            # Extract response
            answer = message.content[0].text
            logger.info(f"Claude generated answer ({len(answer)} chars)")
            return answer

        except Exception as e:
            logger.error(f"Claude API error: {e}")
            raise

    def _query_deepseek(
        self,
        question: str,
        context: str,
        system_prompt: Optional[str] = None
    ) -> str:
        """Query DeepSeek API"""
        if not self.deepseek_available:
            raise Exception("DeepSeek API not available")

        # Default system prompt for firewall queries
        if system_prompt is None:
            system_prompt = """You are a network security expert analyzing firewall configurations and network device data.

Your task is to analyze the provided context and answer the user's question accurately and concisely.

Guidelines:
1. For firewall rule queries, format results as clear tables
2. Match IP ranges properly (e.g., 10.10.10.0/24 includes all IPs from 10.10.10.0 to 10.10.10.255)
3. Include "any" or "0.0.0.0/0" rules that would match the query
4. Be precise about source/destination and port/protocol details
5. Cite the device name for each rule
6. If no matching rules found, say so clearly"""

        # Build messages
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"""RETRIEVED CONTEXT FROM DEVICE CONFIGURATIONS:
{context}

USER QUESTION: {question}

Provide a clear, accurate answer based on the context above."""}
        ]

        try:
            # Call DeepSeek API
            response = requests.post(
                f"{self.deepseek_base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.deepseek_api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.deepseek_model,
                    "messages": messages,
                    "max_tokens": self.max_tokens,
                    "temperature": self.temperature
                },
                timeout=60
            )

            if response.status_code == 200:
                result = response.json()
                answer = result["choices"][0]["message"]["content"]
                logger.info(f"DeepSeek generated answer ({len(answer)} chars)")
                return answer
            else:
                error_msg = f"DeepSeek API returned status {response.status_code}: {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)

        except Exception as e:
            logger.error(f"DeepSeek API error: {e}")
            raise

    def _query_ollama(
        self,
        question: str,
        context: str,
        system_prompt: Optional[str] = None
    ) -> str:
        """Query Ollama local LLM as fallback"""
        if not self.ollama_available:
            raise Exception("Ollama not available")

        if system_prompt is None:
            system_prompt = "You are a network security expert. Analyze firewall rules and device configurations accurately."

        # Build prompt
        prompt = f"""{system_prompt}

CONTEXT:
{context}

QUESTION: {question}

ANSWER:"""

        try:
            # Call Ollama API
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": "deepseek-coder:6.7b",
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.1,
                        "num_predict": 1024
                    }
                },
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                answer = result.get("response", "No response generated")
                logger.info(f"Ollama generated answer ({len(answer)} chars)")
                return answer
            else:
                raise Exception(f"Ollama returned status {response.status_code}")

        except Exception as e:
            logger.error(f"Ollama API error: {e}")
            raise

    def _format_raw_context(self, context: str) -> str:
        """Format raw context when no LLM is available"""
        return f"""**RAG Search Results** (No LLM available - showing raw context)

{context}

---
*Note: No AI model is currently available to interpret these results. The above is raw configuration data from your devices.*"""

    def generate_firewall_table(
        self,
        firewall_rules: List[Dict[str, Any]],
        query: str
    ) -> str:
        """
        Generate a formatted firewall rules table using Claude

        Args:
            firewall_rules: List of firewall rule metadata dicts
            query: Original user query

        Returns:
            Formatted table as markdown/text
        """
        # Build context from rules
        context = "\n\n".join([
            f"""Rule: {rule.get('rule_name', 'Unknown')}
Device: {rule.get('device_name', 'Unknown')}
Source: {rule.get('source_ips', 'any')}
Destination: {rule.get('dest_ips', 'any')}
Ports: {rule.get('ports', 'any')}
Action: {rule.get('action', 'unknown')}"""
            for rule in firewall_rules
        ])

        prompt = f"""Format these firewall rules as a clear markdown table:

{context}

Original query: {query}"""

        result = self.generate_answer(
            user_question=prompt,
            context=context,
            system_prompt="You are a firewall configuration formatter. Create clear, readable tables."
        )

        return result["answer"]

    def get_status(self) -> Dict[str, Any]:
        """Get status of DeepSeek, Claude and Ollama availability"""
        return {
            "deepseek_available": self.deepseek_available,
            "deepseek_model": self.deepseek_model if self.deepseek_available else None,
            "claude_available": self.claude_available,
            "claude_model": self.model if self.claude_available else None,
            "ollama_available": self.ollama_available,
            "ollama_url": self.ollama_url,
            "fallback_enabled": self.fallback_to_ollama,
            "primary_llm": "DeepSeek" if self.use_deepseek else "Claude"
        }

    def test_connection(self) -> Dict[str, bool]:
        """Test connections to DeepSeek, Claude and Ollama"""
        results = {
            "deepseek": False,
            "claude": False,
            "ollama": False
        }

        # Test DeepSeek
        if hasattr(self, 'use_deepseek') and self.use_deepseek and self.deepseek_available:
            try:
                response = requests.post(
                    f"{self.deepseek_base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.deepseek_api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.deepseek_model,
                        "messages": [{"role": "user", "content": "Test"}],
                        "max_tokens": 10
                    },
                    timeout=10
                )
                results["deepseek"] = response.status_code == 200
                logger.info(f"DeepSeek connection test: {'SUCCESS' if results['deepseek'] else 'FAILED'}")
            except Exception as e:
                logger.error(f"DeepSeek connection test failed: {e}")

        # Test Claude
        if self.claude_available:
            try:
                message = self.client.messages.create(
                    model=self.model,
                    max_tokens=10,
                    messages=[{"role": "user", "content": "Test"}]
                )
                results["claude"] = True
                logger.info("Claude connection test: SUCCESS")
            except Exception as e:
                logger.error(f"Claude connection test failed: {e}")

        # Test Ollama
        if self.ollama_available:
            try:
                response = requests.post(
                    f"{self.ollama_url}/api/generate",
                    json={
                        "model": "deepseek-coder:6.7b",
                        "prompt": "Test",
                        "stream": False,
                        "options": {"num_predict": 5}
                    },
                    timeout=10
                )
                results["ollama"] = response.status_code == 200
                logger.info(f"Ollama connection test: {'SUCCESS' if results['ollama'] else 'FAILED'}")
            except Exception as e:
                logger.error(f"Ollama connection test failed: {e}")

        return results
