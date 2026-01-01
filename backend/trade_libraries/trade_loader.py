"""
Trade Library Dynamic Loader
============================
VERIFIED FIELD STANDARDS BY USA CONSTRUCTION INC.
Serving America Since 1986 - 40 Years of Industry Experience

This module provides dynamic loading of trade library chunks based on
user trade selection. It ensures AI context management by only loading
relevant chunks and preventing data mixing/hallucination.
"""

import json
import os
import logging
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
from functools import lru_cache

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Base path for trade library chunks
LIBRARY_PATH = os.path.dirname(os.path.abspath(__file__))

# Mapping of trade names to their library chunks
TRADE_TO_CHUNKS = {
    # Division 06 - Framing trades
    "framing": ["division_06_framing"],
    "wood framing": ["division_06_framing"],
    "carpentry": ["division_06_framing"],
    "lumber": ["division_06_framing"],
    
    # Division 07 - Thermal/Moisture trades
    "stucco": ["division_07_stucco"],
    "exterior stucco": ["division_07_stucco"],
    "insulation": ["division_07_thermal"],
    "roofing": ["division_07_thermal"],
    "siding": ["division_07_thermal"],
    "thermal": ["division_07_thermal"],
    
    # Division 09 - Finishes trades
    "drywall": ["division_09_drywall"],
    "gypsum": ["division_09_drywall"],
    "sheetrock": ["division_09_drywall"],
    "painting": ["division_09_painting"],
    "interior paint": ["division_09_painting"],
    "exterior paint": ["division_09_painting"],
    "paint": ["division_09_painting"],
    
    # Combined selections
    "general": ["division_06_framing", "division_09_drywall"],
    "full takeoff": [
        "division_06_framing",
        "division_07_stucco",
        "division_07_thermal",
        "division_09_drywall",
        "division_09_painting"
    ]
}

# Available chunk files
AVAILABLE_CHUNKS = [
    "division_06_framing",
    "division_07_stucco",
    "division_07_thermal",
    "division_09_drywall",
    "division_09_painting"
]


@dataclass
class ChunkMetadata:
    """Metadata for a loaded chunk"""
    quality_seal: str
    heritage: str
    version: str
    division: str
    division_name: str
    chunk_name: str
    description: str
    last_updated: str
    verified: bool = False


@dataclass
class LoadedChunk:
    """Represents a loaded trade library chunk"""
    name: str
    metadata: ChunkMetadata
    data: Dict
    is_valid: bool = True
    

@dataclass
class TradeContext:
    """
    AI Context container that holds only active trade chunks.
    Ensures AI parser only accesses relevant data.
    """
    active_trades: List[str] = field(default_factory=list)
    loaded_chunks: Dict[str, LoadedChunk] = field(default_factory=dict)
    chunk_names: Set[str] = field(default_factory=set)
    
    def get_materials(self, chunk_name: str) -> Optional[Dict]:
        """Get materials from a specific chunk"""
        if chunk_name in self.loaded_chunks:
            return self.loaded_chunks[chunk_name].data.get("materials")
        return None
    
    def get_calculation_standards(self, chunk_name: str) -> Optional[Dict]:
        """Get calculation standards from a specific chunk"""
        if chunk_name in self.loaded_chunks:
            return self.loaded_chunks[chunk_name].data.get("calculation_standards")
        return None
    
    def get_all_materials(self) -> Dict:
        """Get all materials from all loaded chunks"""
        all_materials = {}
        for chunk_name, chunk in self.loaded_chunks.items():
            if "materials" in chunk.data:
                all_materials[chunk_name] = chunk.data["materials"]
        return all_materials
    
    def is_chunk_loaded(self, chunk_name: str) -> bool:
        """Check if a specific chunk is loaded"""
        return chunk_name in self.chunk_names


class TradeLibraryLoader:
    """
    Dynamic loader for trade library chunks.
    
    Features:
    - Loads only required chunks based on trade selection
    - Validates chunk integrity via quality seal
    - Provides AI context management
    - Prevents cross-contamination between trade data
    """
    
    def __init__(self):
        self.library_path = LIBRARY_PATH
        self._chunk_cache: Dict[str, LoadedChunk] = {}
        self._current_context: Optional[TradeContext] = None
        logger.info("TradeLibraryLoader initialized")
        logger.info(f"Library path: {self.library_path}")
    
    def _load_chunk_file(self, chunk_name: str) -> Optional[Dict]:
        """Load a single chunk file from disk"""
        file_path = os.path.join(self.library_path, f"{chunk_name}.json")
        
        if not os.path.exists(file_path):
            logger.error(f"Chunk file not found: {file_path}")
            return None
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                logger.info(f"Loaded chunk: {chunk_name}")
                return data
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error in {chunk_name}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error loading {chunk_name}: {e}")
            return None
    
    def _validate_chunk(self, chunk_data: Dict) -> bool:
        """
        Validate chunk integrity via quality seal.
        Ensures the chunk has proper USA Construction Inc. verification.
        """
        if not chunk_data:
            return False
        
        metadata = chunk_data.get("metadata", {})
        
        # Check for quality seal
        quality_seal = metadata.get("quality_seal", "")
        if "USA Construction Inc" not in quality_seal:
            logger.warning("Chunk missing USA Construction Inc. quality seal")
            return False
        
        # Check for heritage marker
        heritage = metadata.get("heritage", "")
        if "1986" not in heritage:
            logger.warning("Chunk missing '1986' heritage marker")
            return False
        
        # Check for required metadata fields
        required_fields = ["version", "division", "chunk_name"]
        for field_name in required_fields:
            if field_name not in metadata:
                logger.warning(f"Chunk missing required field: {field_name}")
                return False
        
        logger.info(f"Chunk validated: {metadata.get('chunk_name')} - Quality seal verified")
        return True
    
    def _parse_metadata(self, chunk_data: Dict) -> ChunkMetadata:
        """Parse chunk metadata into structured format"""
        meta = chunk_data.get("metadata", {})
        return ChunkMetadata(
            quality_seal=meta.get("quality_seal", ""),
            heritage=meta.get("heritage", ""),
            version=meta.get("version", "0.0.0"),
            division=meta.get("division", ""),
            division_name=meta.get("division_name", ""),
            chunk_name=meta.get("chunk_name", ""),
            description=meta.get("description", ""),
            last_updated=meta.get("last_updated", ""),
            verified=True
        )
    
    def load_chunk(self, chunk_name: str, use_cache: bool = True) -> Optional[LoadedChunk]:
        """
        Load a single chunk by name.
        
        Args:
            chunk_name: Name of the chunk (e.g., 'division_06_framing')
            use_cache: Whether to use cached version if available
            
        Returns:
            LoadedChunk object or None if loading fails
        """
        # Check cache first
        if use_cache and chunk_name in self._chunk_cache:
            logger.info(f"Using cached chunk: {chunk_name}")
            return self._chunk_cache[chunk_name]
        
        # Load from file
        chunk_data = self._load_chunk_file(chunk_name)
        if not chunk_data:
            return None
        
        # Validate chunk
        is_valid = self._validate_chunk(chunk_data)
        
        # Parse metadata
        metadata = self._parse_metadata(chunk_data)
        metadata.verified = is_valid
        
        # Create loaded chunk
        loaded_chunk = LoadedChunk(
            name=chunk_name,
            metadata=metadata,
            data=chunk_data,
            is_valid=is_valid
        )
        
        # Cache the chunk
        self._chunk_cache[chunk_name] = loaded_chunk
        
        return loaded_chunk
    
    def load_chunks_for_trades(self, trades: List[str]) -> TradeContext:
        """
        Load only the specific library chunks required by user's trade selection.
        
        This is the main entry point for dynamic loading. It ensures:
        1. Only relevant chunks are loaded
        2. AI context is properly managed
        3. No cross-contamination between trade data
        
        Args:
            trades: List of trade names (e.g., ['Drywall', 'Painting'])
            
        Returns:
            TradeContext containing only the active chunks
        """
        context = TradeContext(active_trades=trades)
        chunks_to_load: Set[str] = set()
        
        # Determine which chunks to load based on trade selection
        for trade in trades:
            trade_lower = trade.lower().strip()
            
            if trade_lower in TRADE_TO_CHUNKS:
                chunks_to_load.update(TRADE_TO_CHUNKS[trade_lower])
            else:
                # Try partial matching
                for key, chunks in TRADE_TO_CHUNKS.items():
                    if trade_lower in key or key in trade_lower:
                        chunks_to_load.update(chunks)
                        break
        
        # If no specific chunks found, default to general
        if not chunks_to_load:
            logger.warning(f"No specific chunks found for trades: {trades}. Using general.")
            chunks_to_load = set(TRADE_TO_CHUNKS["general"])
        
        logger.info(f"Loading chunks for trades {trades}: {chunks_to_load}")
        
        # Load each required chunk
        for chunk_name in chunks_to_load:
            loaded = self.load_chunk(chunk_name)
            if loaded and loaded.is_valid:
                context.loaded_chunks[chunk_name] = loaded
                context.chunk_names.add(chunk_name)
            else:
                logger.warning(f"Failed to load or validate chunk: {chunk_name}")
        
        self._current_context = context
        logger.info(f"Trade context created with {len(context.loaded_chunks)} chunks")
        
        return context
    
    def get_current_context(self) -> Optional[TradeContext]:
        """Get the current active trade context"""
        return self._current_context
    
    def clear_context(self):
        """Clear the current trade context"""
        self._current_context = None
        logger.info("Trade context cleared")
    
    def get_available_chunks(self) -> List[Dict]:
        """Get list of all available chunks with their metadata"""
        chunks_info = []
        
        for chunk_name in AVAILABLE_CHUNKS:
            loaded = self.load_chunk(chunk_name)
            if loaded:
                chunks_info.append({
                    "name": chunk_name,
                    "division": loaded.metadata.division,
                    "division_name": loaded.metadata.division_name,
                    "description": loaded.metadata.description,
                    "version": loaded.metadata.version,
                    "verified": loaded.is_valid,
                    "quality_seal": loaded.metadata.quality_seal,
                    "heritage": loaded.metadata.heritage
                })
        
        return chunks_info
    
    def get_chunk_for_trade(self, trade: str) -> Optional[str]:
        """Get the primary chunk name for a given trade"""
        trade_lower = trade.lower().strip()
        
        if trade_lower in TRADE_TO_CHUNKS:
            chunks = TRADE_TO_CHUNKS[trade_lower]
            return chunks[0] if chunks else None
        
        return None
    
    def get_framing_data(self) -> Optional[Dict]:
        """Convenience method to get Division 06 framing data"""
        chunk = self.load_chunk("division_06_framing")
        return chunk.data if chunk else None
    
    def get_drywall_data(self) -> Optional[Dict]:
        """Convenience method to get Division 09 drywall data"""
        chunk = self.load_chunk("division_09_drywall")
        return chunk.data if chunk else None
    
    def get_painting_data(self) -> Optional[Dict]:
        """Convenience method to get Division 09 painting data"""
        chunk = self.load_chunk("division_09_painting")
        return chunk.data if chunk else None
    
    def get_stucco_data(self) -> Optional[Dict]:
        """Convenience method to get Division 07 stucco data"""
        chunk = self.load_chunk("division_07_stucco")
        return chunk.data if chunk else None
    
    def get_thermal_data(self) -> Optional[Dict]:
        """Convenience method to get Division 07 thermal data"""
        chunk = self.load_chunk("division_07_thermal")
        return chunk.data if chunk else None


# Singleton instance
_loader_instance: Optional[TradeLibraryLoader] = None


def get_loader() -> TradeLibraryLoader:
    """Get the singleton TradeLibraryLoader instance"""
    global _loader_instance
    if _loader_instance is None:
        _loader_instance = TradeLibraryLoader()
    return _loader_instance


# Convenience functions for quick access
def load_trade_context(trades: List[str]) -> TradeContext:
    """Load trade context for given trades"""
    return get_loader().load_chunks_for_trades(trades)


def get_materials_for_trade(trade: str) -> Optional[Dict]:
    """Get materials for a specific trade"""
    loader = get_loader()
    chunk_name = loader.get_chunk_for_trade(trade)
    if chunk_name:
        chunk = loader.load_chunk(chunk_name)
        if chunk:
            return chunk.data.get("materials")
    return None


def get_calculation_standards_for_trade(trade: str) -> Optional[Dict]:
    """Get calculation standards for a specific trade"""
    loader = get_loader()
    chunk_name = loader.get_chunk_for_trade(trade)
    if chunk_name:
        chunk = loader.load_chunk(chunk_name)
        if chunk:
            return chunk.data.get("calculation_standards")
    return None
