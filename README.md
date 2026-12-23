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
The bilingual section `#t-shirts` lists El Boom, Padre Ramos, Mechapa, Aposentillo, Jiquilillo and La Isla. El Boom and Padre Ramos display actual model photos; Mechapa displays the women's cropped front/back design. Click any image to view the complete original. The other designs have neutral placeholder silhouettes only. Prices, sizes and availability remain unconfirmed; each design has a prefilled WhatsApp enquiry.
- Each article has a stable `data-merch-spot` slug in `content/home-template.html.txt`. Upload owner-provided pictures under `assets/t-shirts/` and follow an existing photographed card's markup: wrap the image in a `merch-photo-link` linking to its exact source, set intrinsic dimensions, provide `data-alt-en` and `data-alt-es`, and use `merch-model` for a model photo or `merch-design` for a full design mockup. Update the bilingual style caption, then regenerate and validate with `python scripts/build_catalog.py` and `python scripts/check_catalog.py`.
- Duplicate a card with a unique slug to add further beaches. Confirm the product details and photo/print rights before listing prices or stock. Keep all visible copy in both `data-en` and `data-es`.


## Catalogue, tour and community update (December 2026)

The homepage now contains 21 boards (four newly supplied originals: Robert August 9′0″, Torq Pintail 7′6″, South Point 8′6″ and Torq 9′0″). Every board has a crawlable detail URL under `boards/<slug>/`, with a Spanish counterpart under `es/boards/<slug>/`. The horseback riding page uses the three existing real tour photographs; no fictional tour packages, rates, dimensions or photos have been added. The two distinct Wavestorm boards retain their own URLs and photographs. The new board specifications are limited to the length, brand and visible features; confirm volume, construction, model details and fin setup with Bodhi.

### Add useful links — no build needed
1. Open the [link entry helper](https://idpuga.github.io/bodhis-boards-horses/community/editor.html).
2. Enter name, public website, optional English/Spanish description and the relationship. Click **Generate link entry** and **Copy entry**.
3. Click **Open GitHub editor**, sign into a GitHub account with write access (or ask Ignacio to review a proposed edit), then paste immediately before `<!-- END COMMUNITY LINKS -->`. Commit the edit to main or submit a PR. Existing GitHub Pages publication serves the updated HTML; there is no backend or automatic guest publishing.
4. Review the published [community directory](https://idpuga.github.io/bodhis-boards-horses/community/). Only add legitimate relevant resources with permission where appropriate; paid/compensated placements should be disclosed and use `rel="sponsored"`. Do not trade links purely to manipulate search rankings. Surf Hour and local guide listings are useful resources, not claims of formal partnership.

### Update local guide listings
Edit `content/local-guide.json` to add, remove or update a place with a unique slug, category (`stay`, `eat`, `explore`), initials, name, English and Spanish descriptions, Google Maps URL and optional official website. Run the catalogue build and check scripts below. Both homepages and the community directory's `BEGIN LOCAL GUIDE LINKS` block are synchronized from this file. Keep manually added collaboration links outside that block, immediately before `END COMMUNITY LINKS`; the build preserves those entries.

After the DNS cutover, use `https://www.bodhisboards.com/community/editor.html`. The GitHub edit link remains valid.

### Update boards or horse photos
- Board details: `content/boards.json`; tour details: `content/tour.json`. Each photo entry has a relative `src`, English and Spanish alt text, and actual pixel width/height. Upload real images under assets/ and append photo entries; galleries support multiple photos and full-size links. Do not rename a published slug without a redirect plan.
- The tour's `guest_galleries` array links to the original Tripadvisor horse-tour reviews and Google Maps photo listing. Guest images stay on those platforms unless Bodhi or the photographer provides original photos and confirms permission to reproduce them on the business website. Keep source links and provide descriptive bilingual alt text for any approved additions.
- The homepage source lives in `content/home-template.html.txt`. Edit that template, not the generated EN/ES homepages. The build synchronizes the designated local guide block in community HTML while preserving manually maintained links.
- Install Python 3 and `lxml` (`python -m pip install lxml`). From repository root run `python scripts/build_catalog.py`, review the generated files and commit both source and output, including new photos. No new deploy workflow or Pages settings are required.
- The default build is preview-safe. It generates 47 public routes at launch (EN/ES home, 21 board detail pairs, one bilingual tour pair, one shared community directory) with canonical URLs, language alternates, page titles, social metadata, descriptive image alt text, structured Service/Breadcrumb data and sitemap. It leaves all public pages noindex and robots disallowed. Internal brand and editor pages remain noindex. Production indexing requires an explicit launch decision and `python scripts/build_catalog.py --production`. After launch, always use that option for updates until launch status is moved to a config file. Verify the contact number before enabling indexing.

### Custom-domain cutover (not yet performed)
- Keep `www.bodhisboards.com` as the canonical host, since the existing site used www. Confirm whether the registrar/DNS dashboard is Squarespace (not Foursquare), and check authoritative nameservers before making changes. Export or screenshot the existing DNS records and inventory old URLs/content first. Preserve MX, TXT, SPF/DKIM/DMARC and all unrelated subdomains.
- From GitHub account **Settings → Pages**, verify `bodhisboards.com` with the exact TXT value GitHub generates. Leave verification TXT in place. In repository **Settings → Pages**, save custom domain `www.bodhisboards.com` only at the agreed cutover, after verifying ownership. GitHub will create the appropriate CNAME file for root branch publication.
- In the authoritative DNS dashboard, replace only conflicting website A/AAAA/CNAME records, setting four apex A records: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`. Set the `www` CNAME to `idpuga.github.io` (no path). Optional IPv6 records must match GitHub's published addresses; remove conflicting old web AAAA records. No wildcard DNS.
- Confirm both apex and www resolution, Pages domain check, HTTPS certificate and automatic redirect from apex to www; enable HTTPS. Do not cancel old hosting or transfer the domain until confirmed and any email/other hosting implications are reviewed. If old indexed paths differ, preserve their content at the same URLs or configure real HTTP 301 redirects through a provider capable of redirects; plain static Pages HTML redirects are not equivalent.
- Confirm content, legal/contact info and photo rights. Build with `--production`, commit, confirm robots.txt allows crawl, canonical URLs resolve and sitemap is live, then submit it to Google Search Console. Verify no old parallel site is indexed. Monitor URLs and restore old DNS records if cutover fails.
- Official references: https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site and https://support.squarespace.com/hc/en-us/articles/215744668-Point-a-Squarespace-domain-to-another-site.

### Illustrated logo and favicon
Bodhi's supplied illustrated artwork is preserved verbatim in `assets/bodhi-illustrated.webp`. Square 16/32/48px favicon variants and a 180px touch icon are resized from it. The original horizontal wordmark remains in the navigation. The illustrated artwork is a WhatsApp contact link in the EN/ES homepage closing area and on detail/community page footers, using the same existing general enquiry URL. The favicon itself is browser chrome and cannot be made a WhatsApp link. All favicon paths are relative to work on the project preview and the future custom domain. No change to the unconfirmed contact number or indexing gate.
