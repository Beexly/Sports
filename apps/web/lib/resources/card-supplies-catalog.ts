export interface SupplyItem {
  name: string;
  category: string;
  description: string;
  amazonQuery: string;
  recommendedUse: string;
}

export const CARD_SUPPLY_ITEMS: SupplyItem[] = [
  // 1. Grading & Submission Protection (6 items)
  {
    name: "Semi-Rigid Card Holders",
    category: "Grading & Submission Protection",
    description: "Industry-standard submission holders required by PSA, BGS, and SGC for clean, damage-free grading intake.",
    amazonQuery: "semi-rigid card holders",
    recommendedUse: "PSA & SGC submissions",
  },
  {
    name: "Penny Sleeves",
    category: "Grading & Submission Protection",
    description: "Ultra-clear, acid-free archival polyethylene sleeves preventing surface micro-scratches prior to holder insertion.",
    amazonQuery: "penny sleeves",
    recommendedUse: "Base protection before semi-rigid",
  },
  {
    name: "35pt Magnetic One-Touch",
    category: "Grading & Submission Protection",
    description: "UV-blocking magnetic enclosure with diamond recessed corners to protect pristine foil corners and edges.",
    amazonQuery: "35pt magnetic one-touch",
    recommendedUse: "High-value raw display",
  },
  {
    name: "Microfiber Grading Cloth",
    category: "Grading & Submission Protection",
    description: "Lint-free, optical-grade microfiber weave for removing surface fingerprints and dust without abrading chrome coatings.",
    amazonQuery: "microfiber grading cloth",
    recommendedUse: "Pre-grade surface wiping",
  },
  {
    name: "Centering Loupe",
    category: "Grading & Submission Protection",
    description: "10x-30x optical magnification with integrated reticle measuring 50/50 and 60/40 border ratios accurately.",
    amazonQuery: "centering loupe",
    recommendedUse: "Pre-submission centering measurement",
  },
  {
    name: "Archival Team Bags",
    category: "Grading & Submission Protection",
    description: "Resealable protective poly bags that seal magnetic holders and top loaders against ambient moisture and scuffs.",
    amazonQuery: "archival team bags",
    recommendedUse: "Outer dust & moisture seal",
  },

  // 2. Storage & Vault Cases (6 items)
  {
    name: "Waterproof Slab Case",
    category: "Storage & Vault Cases",
    description: "Heavy-duty locking hard case with high-density precut foam slots engineered to transport 50+ graded slabs securely.",
    amazonQuery: "waterproof slab case",
    recommendedUse: "Card show & vault transit",
  },
  {
    name: "3-Row Monster Box",
    category: "Storage & Vault Cases",
    description: "Reinforced corrugated storage box holding up to 3,000 cards or 800+ standard top loaders in labeled rows.",
    amazonQuery: "3-row monster box",
    recommendedUse: "Bulk inventory & set sorting",
  },
  {
    name: "Top Loaders 3x4",
    category: "Storage & Vault Cases",
    description: "Rigid polyvinyl chloride plastic protectors keeping standard trading cards flat, secure, and protected in inventory.",
    amazonQuery: "top loaders 3x4",
    recommendedUse: "Everyday trading & storage",
  },
  {
    name: "Card Dividers",
    category: "Storage & Vault Cases",
    description: "Heavyweight polypropylene index tabs designed to categorize sets, teams, and player inventory neatly.",
    amazonQuery: "card dividers",
    recommendedUse: "Inventory organization",
  },
  {
    name: "Silica Gel Desiccant Packs",
    category: "Storage & Vault Cases",
    description: "Food-grade moisture adsorbing packets preventing humidity warping and chrome peeling inside storage boxes.",
    amazonQuery: "silica gel desiccant packs",
    recommendedUse: "Vault & case climate control",
  },
  {
    name: "Thermal Label Printer",
    category: "Storage & Vault Cases",
    description: "Inkless high-speed 4x6 label printer for fast outbound shipping labels and professional inventory barcoding.",
    amazonQuery: "thermal label printer",
    recommendedUse: "Break fulfillment & shipping",
  },

  // 3. Breaking & Studio Desk (6 items)
  {
    name: "Overhead 4K Document Camera Mount",
    category: "Breaking & Studio Desk",
    description: "Articulated desk-clamp boom arm providing stable, glare-free vertical camera positioning for live breaks and high-res card inspections.",
    amazonQuery: "overhead 4k document camera mount",
    recommendedUse: "Live streaming & macro inspection",
  },
  {
    name: "LED Key Light Panel",
    category: "Breaking & Studio Desk",
    description: "Even, high-CRI diffusion lighting eliminating harsh hot spots on refractors, holograms, and slab acrylic.",
    amazonQuery: "led key light panel",
    recommendedUse: "Glare-free studio lighting",
  },
  {
    name: "Anti-Static Playmat",
    category: "Breaking & Studio Desk",
    description: "Smooth stitched-edge neoprene working surface that cushions cards during sorting and eliminates static cling.",
    amazonQuery: "anti-static playmat",
    recommendedUse: "Clean breaking desk surface",
  },
  {
    name: "Acrylic Card Stands",
    category: "Breaking & Studio Desk",
    description: "Crystal-clear display easels designed to showcase featured hits, one-touches, and slabs on camera without distraction.",
    amazonQuery: "acrylic card stands",
    recommendedUse: "On-camera card showcase",
  },
  {
    name: "Bubble Mailers #000",
    category: "Breaking & Studio Desk",
    description: "4x8 padded Kraft mailers engineered for safe single-card and small team-bag delivery via standard postal services.",
    amazonQuery: "bubble mailers 000",
    recommendedUse: "Secure customer mailouts",
  },
  {
    name: "Painters Tape",
    category: "Breaking & Studio Desk",
    description: "Low-tack masking tape that seals top loaders securely without leaving sticky adhesive residue on plastic.",
    amazonQuery: "painters tape",
    recommendedUse: "Residue-free top loader sealing",
  },

  // 4. Football Film & Quantitative Study (4 items)
  {
    name: "Grid Notebook",
    category: "Football Film & Quantitative Study",
    description: "Heavyweight dot-grid engineer notebook for schematic charting, route concept diagrams, and red zone personnel notes.",
    amazonQuery: "grid notebook",
    recommendedUse: "All-22 schematic charting",
  },
  {
    name: "Dual-Monitor Arm",
    category: "Football Film & Quantitative Study",
    description: "Heavy-duty gas-spring desk mount supporting side-by-side coach's film playback alongside live mathematical odds feeds.",
    amazonQuery: "dual-monitor arm",
    recommendedUse: "Multi-feed film & data workstation",
  },
  {
    name: "Mechanical Keypad",
    category: "Football Film & Quantitative Study",
    description: "Dedicated programmable macro numeric pad for rapid simulation execution, data entry, and video scrubbing.",
    amazonQuery: "mechanical keypad",
    recommendedUse: "Rapid simulation shortcuts",
  },
  {
    name: "Noise-Canceling Studio Headphones",
    category: "Football Film & Quantitative Study",
    description: "Closed-back active noise-canceling headphones for long deep-focus film breakdown and coach interview audio review.",
    amazonQuery: "noise-canceling studio headphones",
    recommendedUse: "Deep-focus film study",
  },
];

export const AMAZON_ASSOCIATES_TAG = "galaxysportse-20";

export function buildAmazonAssociatesUrl(query: string): string {
  const encoded = encodeURIComponent(query).replace(/%20/g, "+");
  return `https://www.amazon.com/s?k=${encoded}&tag=${AMAZON_ASSOCIATES_TAG}`;
}

export const CATEGORIES = [
  "Grading & Submission Protection",
  "Storage & Vault Cases",
  "Breaking & Studio Desk",
  "Football Film & Quantitative Study",
] as const;
