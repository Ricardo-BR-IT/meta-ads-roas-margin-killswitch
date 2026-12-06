# Meta-Ads-ROAS-Margin-Killswitch (META)

Automatically pauses Meta Ad Sets in real-time when the net-margin (Revenue minus COGS, Shipping, and Ad Spend) drops below a pre-set threshold, preventing daily budget bleed and ensuring a minimum 20% net-profit floor on every campaign.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/meta/meta-ads-roas-margin-killswitch
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/meta/meta-ads-roas-margin-killswitch/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/meta/meta-ads-roas-margin-killswitch`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/meta-ads-roas-margin-killswitch/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
