## Basic control panel
- [ ] Power: show and set power in watts (RFPOWER is 0.0–1.0; you convert)
- [ ] Move the window code into a MainWindow class (self.rig, self.label…, no globals)

## Rules engine (start of the "verifier")
- [ ] band_plan.json: US amateur bands with edges, by license class
- [ ] check_frequency(freq_hz, license_class) → allowed? + reason
- [ ] pytest tests: band edges, out-of-band, wrong license class
- [ ] Hook into the UI: refuse illegal frequencies with the reason shown

## Real radio
- [ ] Connect rigctld to your actual radio and run the app against it