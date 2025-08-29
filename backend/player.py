from typing import List, Dict, Optional
from enum import Enum
import pandas as pd
import math


class Position(str, Enum):
    QB = "QB"
    RB = "RB"
    WR = "WR"
    TE = "TE"
    K = "K"
    DST = "DST"


class InjuryStatus(str, Enum):
    HEALTHY = "healthy"
    QUESTIONABLE = "questionable" 
    DOUBTFUL = "doubtful"
    OUT = "out"
    INJURED_RESERVE = "ir"


class Player:
    def __init__(self, name: str, position: Position, team: str = "", 
                 projected_points: float = 0, adp: float = 0, rankings: dict = None,
                 injury_status: InjuryStatus = InjuryStatus.HEALTHY, injury_description: str = ""):
        self.name = name
        self.position = position
        self.team = team
        self.projected_points = projected_points
        self.adp = adp
        self.rankings = rankings or {}
        self.excluded = False  # For tracking excluded players
        self.injury_status = injury_status
        self.injury_description = injury_description


class RecommendationStrategy:
    """Base strategy class for player recommendations"""
    
    def calculate_score(self, player: Player, drafted_players: List[Player], 
                       current_roster: Dict[Position, List[Player]]) -> float:
        raise NotImplementedError
    
    def apply_injury_adjustment(self, base_score: float, player: Player) -> float:
        """Apply injury-based score adjustments"""
        from injury_tracker import injury_tracker
        
        injury_multiplier = injury_tracker.get_injury_severity_score(player.injury_status)
        return base_score * injury_multiplier


class VORStrategy(RecommendationStrategy):
    """Value Over Replacement strategy"""
    
    def __init__(self, replacement_baselines: Dict[Position, float]):
        self.replacement_baselines = replacement_baselines
    
    def calculate_score(self, player: Player, drafted_players: List[Player], 
                       current_roster: Dict[Position, List[Player]]) -> float:
        baseline = self.replacement_baselines.get(player.position, 0)
        vor = player.projected_points - baseline
        
        # Apply roster need multiplier
        position_count = len(current_roster.get(player.position, []))
        need_multiplier = self._get_need_multiplier(player.position, position_count)
        
        base_score = vor * need_multiplier
        
        # Apply injury adjustment
        return self.apply_injury_adjustment(base_score, player)
    
    def _get_need_multiplier(self, position: Position, current_count: int) -> float:
        """Calculate multiplier based on roster needs"""
        position_needs = {
            Position.QB: 1,
            Position.RB: 2,
            Position.WR: 2,
            Position.TE: 1,
            Position.K: 1,
            Position.DST: 1
        }
        
        needed = position_needs.get(position, 1)
        if current_count < needed:
            return 1.0 + (needed - current_count) * 0.2
        return 0.8  # Lower priority for bench players


class ADPStrategy(RecommendationStrategy):
    """Average Draft Position based strategy"""
    
    def calculate_score(self, player: Player, drafted_players: List[Player], 
                       current_roster: Dict[Position, List[Player]]) -> float:
        if not player.adp or player.adp == 0:
            # Use rankings as fallback for ADP
            rank = player.rankings.get('rank', 999)
            base_score = max(0, 300 - rank)
        else:
            base_score = max(0, 300 - player.adp)
        
        # Apply roster need multiplier
        position_count = len(current_roster.get(player.position, []))
        need_multiplier = self._get_need_multiplier(player.position, position_count)
        
        final_score = base_score * need_multiplier
        
        # Apply injury adjustment
        return self.apply_injury_adjustment(final_score, player)
    
    def _get_need_multiplier(self, position: Position, current_count: int) -> float:
        position_needs = {
            Position.QB: 1,
            Position.RB: 2,
            Position.WR: 2,
            Position.TE: 1,
            Position.K: 1,
            Position.DST: 1
        }
        
        needed = position_needs.get(position, 1)
        if current_count < needed:
            return 1.0 + (needed - current_count) * 0.3
        return 0.6


class ExpertStrategy(RecommendationStrategy):
    """Expert-informed strategy based on 2025 fantasy football articles"""
    
    def __init__(self):
        # Priority tiers based on expert consensus
        self.position_priority = {
            Position.WR: 1.0,  # Experts emphasize WR early
            Position.RB: 1.0,  # Still crucial for early rounds
            Position.TE: 0.9,  # Premium TEs valued highly
            Position.QB: 0.7,  # Wait until later rounds
            Position.K: 0.3,   # Stream late
            Position.DST: 0.3  # Stream late
        }
        
        # Sleeper bonus players from expert analysis
        self.sleepers = {
            'R.J. Harvey': 50,
            'Marvin Mims Jr.': 40,
            'TreVeyon Henderson': 45,
            'Ricky Pearsall': 35,
            'Jordan Mason': 30,
            'J.J. McCarthy': 25
        }
        
        # High-powered offenses get bonus
        self.elite_offenses = {
            'DAL': 20, 'BUF': 20, 'KC': 20, 'MIA': 15, 
            'SF': 15, 'DET': 15, 'CIN': 10, 'PHI': 10
        }
    
    def calculate_score(self, player: Player, drafted_players: List[Player], 
                       current_roster: Dict[Position, List[Player]]) -> float:
        rank = player.rankings.get('rank', 999)
        tier = player.rankings.get('tier', 10)
        
        # Base score from ranking
        base_score = max(0, 400 - rank)
        
        # Tier multiplier (lower tiers get bonus)
        if tier and tier <= 2:
            base_score *= 1.3
        elif tier and tier <= 4:
            base_score *= 1.1
        
        # Position priority multiplier
        pos_multiplier = self.position_priority.get(player.position, 0.5)
        base_score *= pos_multiplier
        
        # Roster need adjustment (stronger than other strategies)
        position_count = len(current_roster.get(player.position, []))
        need_multiplier = self._get_expert_need_multiplier(player.position, position_count, rank)
        base_score *= need_multiplier
        
        # Sleeper bonus
        if player.name in self.sleepers:
            base_score += self.sleepers[player.name]
        
        # Elite offense bonus
        if player.team in self.elite_offenses:
            base_score += self.elite_offenses[player.team]
        
        # Special position-based adjustments
        base_score += self._get_position_adjustments(player, rank, position_count)
        
        # Apply injury adjustment
        final_score = self.apply_injury_adjustment(base_score, player)
        
        return max(0, final_score)
    
    def _get_expert_need_multiplier(self, position: Position, current_count: int, rank: int) -> float:
        """Expert-informed roster need multiplier"""
        
        if position == Position.TE:
            # Experts emphasize getting elite TE early
            if current_count == 0:
                if rank <= 3:  # Elite TEs
                    return 1.5
                elif rank <= 8:
                    return 1.2
                else:
                    return 0.8
            else:
                return 0.4  # Don't need multiple TEs
        
        elif position == Position.QB:
            # Experts say wait on QB unless elite dual-threat
            if current_count == 0:
                if rank <= 6:  # Elite QBs
                    return 1.0
                else:
                    return 0.6  # Penalty for early QB
            else:
                return 0.3  # Low priority for backup QB
        
        elif position in [Position.RB, Position.WR]:
            # Standard need multiplier for skill positions
            needed = 2
            if current_count < needed:
                return 1.0 + (needed - current_count) * 0.4
            else:
                return 0.7  # Still value depth
        
        else:  # K, DST
            if current_count == 0:
                return 0.5  # Low priority
            else:
                return 0.1  # Very low priority for multiples
    
    def _get_position_adjustments(self, player: Player, rank: int, position_count: int) -> float:
        """Position-specific adjustments based on expert insights"""
        adjustment = 0
        
        # RB adjustments
        if player.position == Position.RB:
            if rank <= 12:  # Workhorse RBs
                adjustment += 30
            elif rank <= 24:  # Solid RB2s
                adjustment += 15
        
        # WR adjustments
        elif player.position == Position.WR:
            if rank <= 12:  # Elite WR1s
                adjustment += 25
            elif rank <= 24:  # Reliable WR2s
                adjustment += 10
        
        # TE premium
        elif player.position == Position.TE and position_count == 0:
            if rank <= 3:  # Elite TEs like Kittle, McBride
                adjustment += 40
            elif rank <= 8:
                adjustment += 20
        
        return adjustment


class RecommendationEngine:
    def __init__(self, strategy: RecommendationStrategy):
        self.strategy = strategy
    
    def get_recommendations(self, available_players: List[Player], 
                          drafted_players: List[Player], 
                          current_roster: Dict[Position, List[Player]], 
                          count: int = 10) -> List[Dict]:
        """Get top player recommendations"""
        from injury_tracker import injury_tracker
        
        # Filter out excluded players and seriously injured players
        available = [p for p in available_players 
                    if not p.excluded and not injury_tracker.should_exclude_player(p.injury_status)]
        
        recommendations = []
        for player in available:
            score = self.strategy.calculate_score(player, drafted_players, current_roster)
            recommendations.append({
                'player': player,
                'score': score,
                'reasoning': self._generate_reasoning(player, score, current_roster)
            })
        
        # Sort by score and return top recommendations
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        return recommendations[:count]
    
    def _generate_reasoning(self, player: Player, score: float, 
                          current_roster: Dict[Position, List[Player]]) -> str:
        """Generate reasoning text for recommendation with expert insights"""
        position_count = len(current_roster.get(player.position, []))
        rank = player.rankings.get('rank', 999)
        tier = player.rankings.get('tier', 10)
        
        # Base reasoning
        if position_count == 0:
            base = f"Fill starter position at {player.position}"
        elif position_count == 1 and player.position in [Position.RB, Position.WR]:
            base = f"Second starter at {player.position}"
        else:
            base = f"Depth at {player.position}"
        
        # Enhanced reasoning based on expert insights
        expert_insights = []
        
        # Elite tier players (Tier 1)
        if tier and tier == 1:
            expert_insights.append("Elite tier 1 player - premium option")
        
        # Position-specific expert insights
        if player.position == Position.RB:
            if rank <= 12:  # RB1 territory
                expert_insights.append("Workhorse RB with high floor and ceiling")
            elif rank <= 24:  # RB2 territory
                expert_insights.append("Solid RB2 option for consistent production")
            else:
                expert_insights.append("Potential breakout candidate or handcuff value")
        
        elif player.position == Position.WR:
            if rank <= 12:  # WR1 territory
                expert_insights.append("Elite WR1 with target volume upside")
            elif rank <= 24:  # WR2 territory
                expert_insights.append("Reliable WR2 with weekly starter potential")
            elif rank <= 36:  # WR3 territory
                expert_insights.append("Solid WR3 with matchup-dependent value")
            else:
                expert_insights.append("High-upside sleeper or depth option")
        
        elif player.position == Position.TE:
            if position_count == 0:
                if rank <= 3:  # Elite TEs
                    expert_insights.append("Premium TE - positional advantage weekly")
                elif rank <= 8:
                    expert_insights.append("Reliable TE1 option in thin position")
                else:
                    expert_insights.append("Streaming option in scarce position")
        
        elif player.position == Position.QB:
            if position_count == 0:
                if rank <= 6:  # Elite QBs
                    expert_insights.append("Dual-threat QB with high ceiling")
                elif rank <= 12:
                    expert_insights.append("Reliable QB1 with solid floor")
                else:
                    expert_insights.append("Late-round value at QB position")
        
        elif player.position == Position.DST:
            if position_count == 0:
                expert_insights.append("Stream defenses based on matchups")
        
        elif player.position == Position.K:
            if position_count == 0:
                expert_insights.append("Kicker from high-scoring offense preferred")
        
        # Team-specific insights
        high_offense_teams = ['DAL', 'BUF', 'KC', 'MIA', 'SF', 'DET']
        if player.team in high_offense_teams:
            expert_insights.append(f"{player.team} high-powered offense increases upside")
        
        # Rookie and breakout insights based on articles
        rookie_sleepers = {
            'R.J. Harvey': 'PFF sleeper - versatile receiving back',
            'Marvin Mims Jr.': 'PFF sleeper - explosive play potential',
            'TreVeyon Henderson': 'ESPN sleeper - clear path to volume',
            'Ricky Pearsall': 'ESPN sleeper - opportunity in 49ers offense'
        }
        
        if player.name in rookie_sleepers:
            expert_insights.append(rookie_sleepers[player.name])
        
        # Combine base reasoning with expert insights
        if expert_insights:
            return f"{base}. {' • '.join(expert_insights[:2])}"  # Limit to 2 insights for readability
        else:
            return base


def create_vor_strategy(players: List[Player]) -> VORStrategy:
    """Create VOR strategy with calculated replacement baselines"""
    baselines = {}
    
    for position in Position:
        position_players = [p for p in players if p.position == position]
        if position_players:
            # Use 24th ranked player as replacement level (2 per team in 12-team league)
            sorted_players = sorted(position_players, 
                                  key=lambda x: x.projected_points, reverse=True)
            if len(sorted_players) >= 24:
                baselines[position] = sorted_players[23].projected_points
            else:
                # If fewer than 24 players, use bottom 25% as baseline
                baseline_index = max(0, int(len(sorted_players) * 0.75))
                baselines[position] = sorted_players[baseline_index].projected_points
        else:
            baselines[position] = 0
    
    return VORStrategy(baselines)