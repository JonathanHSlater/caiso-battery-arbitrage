"""
battery.py
----------
Defines the physical parameters of the grid-scale battery.
"""

from dataclasses import dataclass
import math

@dataclass
class BatteryConfig:
    """
    Physical and economic parameters for a grid-scale battery
    """
    capacity_mwh: float = 400.0 # based around AES Alamitos BESS facility
    max_power_mw: float = 100.0
    roundtrip_efficiency: float = 0.94 # 94% round-trip efficiency based off of Tesla Megapack spec sheet
    soc_min_pct: float = .2 # 20% minimum soc to preserve battery health
    soc_max_pct: float = .8 # 80% maximum soc to preserve battery health
    soc_initial_pct: float = 0.5 # start at 50% state of charge
    degradation_cost_per_mwh: float = 2.0 # standard cited cost for battery degradation

    @property
    def one_way_efficiency(self) -> float:
        """n_charge*n_discharge = roundtrip_efficiency,
        for the sake of simplicity this assumes n_charge = n_discharge = sqrt(roundtrip_efficiency)"""
        return math.sqrt(self.roundtrip_efficiency)
    
    @property
    def soc_min_mwh(self) -> float:
        """Minimum soc in MWh"""
        return self.capacity_mwh * self.soc_min_pct
    
    @property
    def soc_max_mwh(self) -> float:
        """Maximum soc in MWh"""
        return self.capacity_mwh * self.soc_max_pct
    
    @property
    def soc_initial_mwh(self) -> float:
        """Initial soc in MWh"""
        return self.capacity_mwh * self.soc_initial_pct
    
    @property
    def soc_range_mwh(self) -> float:
        """Usable soc range in MWh"""
        return self.soc_max_mwh - self.soc_min_mwh
    
    def __post_init__(self):
        """Validate that the parameters are within reasonable bounds."""
        assert 0 < self.roundtrip_efficiency < 1, "Round-trip efficiency must be between 0 and 1"
        assert 0 <= self.soc_min_pct <= self.soc_initial_pct <= self.soc_max_pct <= 1, "State of charge limits must be between 0 and 1 and min < initial < max"
        assert self.capacity_mwh > 0, "Capacity must be positive"
        assert self.max_power_mw > 0, "Max power must be positive"
        assert self.degradation_cost_per_mwh >= 0, "Degradation cost must be non-negative"

    def __repr__(self):
        """Prints the battery configuration in a readable format."""
        return (
            f"BatteryConfig(\n"
            f"  capacity:        {self.capacity_mwh} MWh\n"
            f"  max_power:       {self.max_power_mw} MW\n"
            f"  roundtrip_eff:   {self.roundtrip_efficiency * 100:.1f}%\n"
            f"  one_way_eff:     {self.one_way_efficiency * 100:.2f}%\n"
            f"  soc_min:         {self.soc_min_mwh} MWh ({self.soc_min_pct*100:.0f}%)\n"
            f"  soc_max:         {self.soc_max_mwh} MWh ({self.soc_max_pct*100:.0f}%)\n"
            f"  soc_initial:     {self.soc_initial_mwh} MWh ({self.soc_initial_pct*100:.0f}%)\n"
            f"  usable_range:    {self.soc_range_mwh} MWh\n"
            f"  degradation:     ${self.degradation_cost_per_mwh}/MWh\n"
            f")"
        )

if __name__ == "__main__":
    battery = BatteryConfig()
    print(battery)