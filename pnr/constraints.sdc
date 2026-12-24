create_clock -name clk -period 100.0 [get_pins pad_clk/pad/IN]
set_clock_uncertainty -setup 0.5 [get_clocks clk]
set_clock_uncertainty -hold 0.10 [get_clocks clk]
# SPI and reset pads are asynchronous: they go through synchronisers, so they carry no timing constraint
