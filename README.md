# Bodhi's Boards & Horses — GitHub Pages design prototype

Static buildless prototype served from the repository root. The original public website at https://www.bodhisboards.com/ was reviewed, not changed. Original logo, all 17 board photographs, all 3 horse-tour photographs and the original wave background are hosted locally in assets/. The JPEG files preserve the original downloaded image bytes; all 21 photographs total approximately 1.6 MB. Images are matched to the original catalogue order, with the wave in the hero and all three horse photographs in the tour gallery. The client authorized reuse of the original logo and photographs for this public design preview. The catalogue has 17 entries transcribed from the original. Dates, prices, availability, horse route/duration, contact number and location need owner confirmation. WhatsApp links provisionally infer +1 from the 707 area code displayed without full E.164 format. Google Maps links are searches, not a verified owner profile. Tripadvisor is the existing public listing. Directory records are independently sourced, not endorsements or commercial partners. The published design preview retains noindex pending owner verification of contact information and approval to replace the original domain.

## Production plan
- Maintain bodhisboards.com; redirect old URLs with 301, add canonical, hreflang EN/ES, sitemap.xml, robots allowing public pages, Open Graph, proper descriptive titles and alt text.
- Publish crawlable bilingual HTML routes: /, /surfboard-rentals, /horseback-riding, /el-boom-surf-report, /aposentillo-guide, /contact and /es equivalents. Prototype is a single-page language toggle; not the final SEO architecture.
- LocalBusiness JSON-LD with verified legal/brand name, E.164 phone, address, areaServed, URL, image, hours, geo if verified, and sameAs confirmed profiles. Do not mark up republished third-party ratings as self-serving review stars.
- Claim and verify Google Business Profile + Tripadvisor owner profile. Match name/address/phone across the web. Request real, non-incentivized reviews and respond. Use the official direct Google review URL and Tripadvisor widget/link if eligible; do not scrape reviews.
- Connect Search Console domain and analytics with appropriate privacy/consent; track booking clicks, board selection, guide outbound clicks and Surf Hour referrals.
- Establish editorial directory with business verified URL/map, category, locality, brief description, image permissions, last checked date; invite reciprocal links from actual partners and disclose paid placement.
- Identify low bandwidth needs: optimize images; lazy-load noncritical images/iframe; avoid large scripts/maps; preserve direct location links.

## Surf Hour public embed - proposed integration
The page uses the owner-provided Surf Hour widget: https://www.surf-hour.com/embed/w/fRyz8Nq35okg7PHG?lang=en&theme=light&days=5&partner=embed. The bilingual toggle updates only the lang parameter. A direct spot link provides a fallback and attribution. The old mock-up is removed. No modifications to idpuga/surf-hour. The remaining architectural notes below describe the earlier proposed contract, retained as historical context.

Proposed new route: GET https://www.surf-hour.com/embed/el-boom?theme=light&lang=en

- Use a maintained public spot ID for El Boom/El Boom de Aserradores; explicitly verify coordinates, orientation, model/source and licensing. If public forecasts are not enabled, add a narrowly scoped public, read-only route with a shared precomputed cache. Never expose user preferences, BYOK/API keys, account grants, cookies, personalized session scoring or calendar.
- Expose timestamps (issued, valid, fetched), wave height m, primary swell period s, direction, wind speed kn and direction; optional tide only if verified. If data stale/missing/partial, label it honestly and suppress unsupported recommendation. Do not fabricate live values. Local timezone America/Managua.
- Response: responsive HTML 100% width, 320-360 px high; no cookies or analytics fingerprinting. Use iframe with limited CSP frame-ancestors allowing https://www.bodhisboards.com and https://bodhisboards.com; include designer preview allowlist only if necessary. No conflicting X-Frame-Options for this route. If hosted externally, no open proxy.
- Link the full card to authorized public Surf Hour spot page, e.g. /spots/el-boom only after route exists, target=_blank rel=noopener; campaign UTM: utm_source=bodhisboards&utm_medium=embed&utm_campaign=el_boom. If login needed, preserve safe redirect.
- Cache public data with effective source metadata; rate-limit endpoint; fallback to link if upstream unavailable; verify mobile and desktop, EN/ES, private-data leakage, stale/offline, 404, and correct referral attribution.
- Plan a separate PR; keep release/production flags disabled until reviewed.

After the route exists, Google Sites: Insert > Embed > Embed code:
```html
<iframe
  src="https://www.surf-hour.com/embed/el-boom?theme=light&lang=en"
  title="El Boom surf forecast by Surf Hour"
  width="100%" height="340" loading="lazy"
  style="border:0;border-radius:12px;display:block"
  referrerpolicy="strict-origin-when-cross-origin">
</iframe>
<p><a href="https://www.surf-hour.com/?utm_source=bodhisboards&amp;utm_medium=embed&amp;utm_campaign=el_boom"
      target="_blank" rel="noopener noreferrer">Full forecast on Surf Hour</a></p>
```
The illustrative embed route above was the proposed contract before the real widget was supplied; the site uses the actual URL specified here instead.

## Source notes
- Original site: https://www.bodhisboards.com/
- Tripadvisor: https://www.tripadvisor.com/Attraction_Review-g15062435-d34595096-Reviews-Bodhi_s_Boards_and_Horse_Tours-Aserradores_Chinandega_Department.html
- https://lasdunassurfresort.com/
- https://www.tripadvisor.com/Hotels-g1869873-Aposentillo_Chinandega_Department-Hotels.html
- https://developers.google.com/search/docs/appearance/structured-data/local-business


## T-shirt collection
The bilingual section `#t-shirts` lists El Boom, Aposentillo, Jiquilillo, Mechapa, Padre Ramos and La Isla. Neutral shirt silhouettes are placeholders only, not product photographs or artwork; prices, sizes and availability are intentionally unspecified. Each design has a prefilled WhatsApp enquiry.
- Each article has a stable `data-merch-spot` slug. To publish actual photos, upload owner-provided picture(s) under `assets/t-shirts/`, replace that card's `.tee-placeholder` and `.merch-photo-note` with one `<img src="assets/t-shirts/<slug>-front.webp" alt="...description..." loading="lazy" decoding="async">` inside `.merch-media`. For front/back shots, add `merch-media-pair` to the media container and include two images. Match file names to the actual uploaded files.
- Duplicate a card with a unique slug to add further beaches. Confirm the product details and photo/print rights before listing prices or stock. Keep all visible copy in both `data-en` and `data-es`.
