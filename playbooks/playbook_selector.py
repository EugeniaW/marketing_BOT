"""Select relevant strategic playbooks for a topic and current commercial context."""

from __future__ import annotations

from core.domain_adapter import route_topic


class PlaybookSelector:
    """Classify a topic into reusable commercial playbook families."""

    ECOMMERCE_HINTS = [
        "ecommerce",
        "e-commerce",
        "dtc",
        "amazon",
        "retail",
        "online store",
        "shopify",
        "独立站",
        "电商",
        "商城",
        "产品页",
        "listing",
        "天猫",
        "京东",
        "tiktok shop",
        "货架",
    ]
    PREMIUM_HINTS = ["premium", "luxury", "high-end", "高端", "premiumization"]

    def select(self, topic: str, context: dict | None = None) -> dict:
        profile = route_topic(topic)
        lower = self._blob(topic, context)
        playbooks: list[str] = []
        reasons: list[str] = []

        ecommerce = any(token in lower for token in self.ECOMMERCE_HINTS)
        ecommerce = ecommerce or (
            profile.get("market_type") in {"consumer_goods", "cross_border_brand"}
            and any(token in lower for token in ["product", "sku", "beauty", "skincare", "护肤", "商品", "shop", "store"])
        )
        if ecommerce:
            playbooks.append("ecommerce")
            reasons.append("Topic and channel context imply product-page, demand-capture, and conversion-system work typical of ecommerce.")

        market_type = profile.get("market_type")
        if market_type == "saas":
            playbooks.append("b2b_saas")
            reasons.append("Domain router classified the topic as SaaS.")
        if market_type == "consumer_goods":
            playbooks.append("consumer_goods")
            reasons.append("Domain router classified the topic as consumer goods.")
        if market_type == "cross_border_brand":
            playbooks.append("cross_border")
            reasons.append("Domain router classified the topic as cross-border brand growth.")
        if any(token in lower for token in self.PREMIUM_HINTS):
            playbooks.append("premium_brand")
            reasons.append("Topic signals premium-brand economics and trust requirements.")
        if not playbooks:
            playbooks.append("general")
            reasons.append("No stronger specialized playbook dominated, so the system falls back to the general playbook.")
        elif "general" not in playbooks:
            playbooks.append("general")

        return {
            "topic": topic,
            "market_type": market_type,
            "playbooks": self._dedupe(playbooks),
            "reasons": reasons,
            "domain_profile": profile,
            "looks_like_ecommerce": "ecommerce" in playbooks,
        }

    def _blob(self, topic: str, context: dict | None) -> str:
        values = [topic or ""]
        context = context or {}
        for key in ["commercial_strategy", "icp_analysis", "channel_strategy"]:
            values.append(str(context.get(key, "")))
        return " ".join(values).lower()

    def _dedupe(self, values: list[str]) -> list[str]:
        seen = set()
        result = []
        for value in values:
            if value in seen:
                continue
            seen.add(value)
            result.append(value)
        return result
