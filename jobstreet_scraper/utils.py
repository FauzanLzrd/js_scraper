"""
Utility module for user agent rotation in Scrapy spiders.
Uses fake-useragent library to provide random, realistic user agents.
"""

from fake_useragent import UserAgent
import random


class UserAgentRotator:
    """
    A utility class for rotating user agents in web scraping.
    Provides random user agents from popular browsers.
    """
    
    def __init__(self, fallbacks=None):
        """
        Initialize the UserAgentRotator.
        
        Args:
            fallbacks (list): List of fallback user agents if fake-useragent fails
        """
        self.ua = UserAgent()
        self.fallbacks = fallbacks or self._get_default_fallbacks()
    
    def _get_default_fallbacks(self):
        """Return a list of default fallback user agents."""
        return [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0',
        ]
    
    def get_random(self):
        """
        Get a random user agent.
        
        Returns:
            str: A random user agent string
        """
        try:
            return self.ua.random
        except Exception:
            # Fallback to default list if fake-useragent fails
            return random.choice(self.fallbacks)
    
    def get_chrome(self):
        """Get a random Chrome user agent."""
        try:
            return self.ua.chrome
        except Exception:
            return random.choice([u for u in self.fallbacks if 'Chrome' in u])
    
    def get_firefox(self):
        """Get a random Firefox user agent."""
        try:
            return self.ua.firefox
        except Exception:
            return random.choice([u for u in self.fallbacks if 'Firefox' in u])
    
    def get_safari(self):
        """Get a random Safari user agent."""
        try:
            return self.ua.safari
        except Exception:
            return random.choice([u for u in self.fallbacks if 'Safari' in u and 'Chrome' not in u])
    
    def get_edge(self):
        """Get a random Edge user agent."""
        try:
            return self.ua.edge
        except Exception:
            return random.choice([u for u in self.fallbacks if 'Edg' in u])


# Singleton instance for easy access
_user_agent_rotator = None


def get_user_agent():
    """
    Get a random user agent (convenience function).
    
    Returns:
        str: A random user agent string
    """
    global _user_agent_rotator
    if _user_agent_rotator is None:
        _user_agent_rotator = UserAgentRotator()
    return _user_agent_rotator.get_random()


def get_user_agent_rotator():
    """
    Get the UserAgentRotator instance.
    
    Returns:
        UserAgentRotator: The rotator instance
    """
    global _user_agent_rotator
    if _user_agent_rotator is None:
        _user_agent_rotator = UserAgentRotator()
    return _user_agent_rotator