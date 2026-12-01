# OnionGuard AI — Model limitations

- Image labels come from dataset folders (healthy/unhealthy, red/white, leaf/bulb). They describe visible appearance.
- Unhealthy visual class is not laboratory confirmation of internal rot, moisture, or chemical spoilage.
- The second image archive in the workspace is truncated and was not used.
- Mandi files cover Ahmedabad, Hyderabad and Mumbai only (2020-01-01 to 2024-01-31). State/district/market were inferred from filenames.
- Empty price days were dropped, not filled, for historical display.
- SARIMAX interpolates missing calendar days only inside model fitting.
- Shelf-life (XGBoost) and weight-loss (LSTM) modules are untrained because no storage experiment files were supplied.
- Sell/store recommendations that depend on weight-loss or spoilage use user-entered scenario values and are labelled hypothetical unless those models are later trained.
- No IoT or physical sensors are part of this software project.
