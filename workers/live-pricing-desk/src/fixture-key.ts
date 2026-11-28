export const SUPPORTED_LEAGUES = [
  "NFL",
  "NBA",
  "NHL",
  "MLB",
  "NCAAF",
  "NCAAB",
] as const;

export type SupportedLeague = (typeof SUPPORTED_LEAGUES)[number];

export const CLEARED_VENUES = [
  "pinnacle",
  "kalshi",
  "underdog",
  "draftkings",
  "fanduel",
  "betmgm",
  "caesars",
  "espnbet",
  "hardrock",
] as const;

export type ClearedVenue = (typeof CLEARED_VENUES)[number];

export type VenueClassification = {
  venueNormalized: string;
  cleared: boolean;
  complianceHold: boolean;
  complianceReason?: string;
};

export interface FixtureKeyInput {
  league: string;
  startTimeUtc: string | Date;
  awayTeam: string;
  homeTeam: string;
}

export interface ParsedFixtureKey {
  fixtureKey: string;
  league: SupportedLeague;
  dateUtc: string;
  awayIso: string;
  homeIso: string;
}

export interface RawVenueQuote {
  venue: string;
  league: string;
  startTimeUtc: string | Date;
  awayTeam: string;
  homeTeam: string;
  marketType: string;
  selection: string;
  line?: number | null;
  americanOdds?: number;
  decimalOdds?: number;
  impliedProb?: number;
  limitUsd?: number;
  timestampUtc: string | Date;
  rawId?: string;
}

export interface ClassifiedVenueQuote extends RawVenueQuote {
  fixtureKey: string;
  league: SupportedLeague;
  dateUtc: string;
  awayIso: string;
  homeIso: string;
  marketKey: string;
  lineKey: string;
  selectionKey: string;
  venueNormalized: string;
  cleared: boolean;
  complianceHold: boolean;
  complianceReason?: string;
}

export interface JoinedVenueMarket {
  joinKey: string;
  fixtureKey: string;
  league: SupportedLeague;
  dateUtc: string;
  awayIso: string;
  homeIso: string;
  marketKey: string;
  lineKey: string;
  line: number | null;
  quotesBySelection: Record<string, Record<string, ClassifiedVenueQuote>>;
  clearedQuotes: ClassifiedVenueQuote[];
}

export interface CrossVenueJoinResult {
  markets: JoinedVenueMarket[];
  complianceHeld: ClassifiedVenueQuote[];
}

const CLEARED_VENUE_SET = new Set<string>(CLEARED_VENUES);

const VENUE_ALIASES: Record<string, string> = {
  pinnacle: "pinnacle",
  pinny: "pinnacle",
  kalshi: "kalshi",
  underdog: "underdog",
  "underdog fantasy": "underdog",
  draftkings: "draftkings",
  "draft kings": "draftkings",
  dk: "draftkings",
  fanduel: "fanduel",
  "fan duel": "fanduel",
  fd: "fanduel",
  betmgm: "betmgm",
  mgm: "betmgm",
  caesars: "caesars",
  czr: "caesars",
  "caesars sportsbook": "caesars",
  espnbet: "espnbet",
  "espn bet": "espnbet",
  hardrock: "hardrock",
  "hard rock": "hardrock",
  "hard rock bet": "hardrock",
  polymarket: "polymarket",
  "polymarket-gamma": "polymarket",
  "polymarket-clob": "polymarket",
  "polymarket gamma": "polymarket",
  poly: "polymarket",
};

function cleanToken(raw: string): string {
  return raw
    .trim()
    .toUpperCase()
    .replace(/\./g, "")
    .replace(/['’`]/g, "")
    .replace(/&/g, "AND")
    .replace(/[^A-Z0-9\s-]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

const NFL_ALIASES: Record<string, string> = {
  ARI: "ARI",
  ARIZONA: "ARI",
  "ARIZONA CARDINALS": "ARI",
  CARDINALS: "ARI",
  ATL: "ATL",
  ATLANTA: "ATL",
  "ATLANTA FALCONS": "ATL",
  FALCONS: "ATL",
  BAL: "BAL",
  BLT: "BAL",
  BALTIMORE: "BAL",
  "BALTIMORE RAVENS": "BAL",
  RAVENS: "BAL",
  BUF: "BUF",
  BUFFALO: "BUF",
  "BUFFALO BILLS": "BUF",
  BILLS: "BUF",
  CAR: "CAR",
  CAROLINA: "CAR",
  "CAROLINA PANTHERS": "CAR",
  PANTHERS: "CAR",
  CHI: "CHI",
  CHICAGO: "CHI",
  "CHICAGO BEARS": "CHI",
  BEARS: "CHI",
  CIN: "CIN",
  CINCINNATI: "CIN",
  "CINCINNATI BENGALS": "CIN",
  BENGALS: "CIN",
  CLE: "CLE",
  CLV: "CLE",
  CLEVELAND: "CLE",
  "CLEVELAND BROWNS": "CLE",
  BROWNS: "CLE",
  DAL: "DAL",
  DALLAS: "DAL",
  "DALLAS COWBOYS": "DAL",
  COWBOYS: "DAL",
  DEN: "DEN",
  DENVER: "DEN",
  "DENVER BRONCOS": "DEN",
  BRONCOS: "DEN",
  DET: "DET",
  DETROIT: "DET",
  "DETROIT LIONS": "DET",
  LIONS: "DET",
  GB: "GB",
  GBP: "GB",
  GNB: "GB",
  "GREEN BAY": "GB",
  "GREEN BAY PACKERS": "GB",
  PACKERS: "GB",
  HOU: "HOU",
  HST: "HOU",
  HOUSTON: "HOU",
  "HOUSTON TEXANS": "HOU",
  TEXANS: "HOU",
  IND: "IND",
  INDIANAPOLIS: "IND",
  "INDIANAPOLIS COLTS": "IND",
  COLTS: "IND",
  JAX: "JAX",
  JAC: "JAX",
  JACKSONVILLE: "JAX",
  "JACKSONVILLE JAGUARS": "JAX",
  JAGUARS: "JAX",
  KC: "KC",
  KCC: "KC",
  KAN: "KC",
  "KANSAS CITY": "KC",
  "KANSAS CITY CHIEFS": "KC",
  CHIEFS: "KC",
  LV: "LV",
  LVR: "LV",
  OAK: "LV",
  "LAS VEGAS": "LV",
  "LAS VEGAS RAIDERS": "LV",
  RAIDERS: "LV",
  LAC: "LAC",
  SD: "LAC",
  SDG: "LAC",
  "LA CHARGERS": "LAC",
  "LOS ANGELES CHARGERS": "LAC",
  CHARGERS: "LAC",
  LAR: "LAR",
  LA: "LAR",
  STL: "LAR",
  "LA RAMS": "LAR",
  "LOS ANGELES RAMS": "LAR",
  RAMS: "LAR",
  MIA: "MIA",
  MIAMI: "MIA",
  "MIAMI DOLPHINS": "MIA",
  DOLPHINS: "MIA",
  MIN: "MIN",
  MINNESOTA: "MIN",
  "MINNESOTA VIKINGS": "MIN",
  VIKINGS: "MIN",
  NE: "NE",
  NEP: "NE",
  NWE: "NE",
  "NEW ENGLAND": "NE",
  "NEW ENGLAND PATRIOTS": "NE",
  PATRIOTS: "NE",
  NO: "NO",
  NOS: "NO",
  NOR: "NO",
  "NEW ORLEANS": "NO",
  "NEW ORLEANS SAINTS": "NO",
  SAINTS: "NO",
  NYG: "NYG",
  "NY GIANTS": "NYG",
  "NEW YORK GIANTS": "NYG",
  GIANTS: "NYG",
  NYJ: "NYJ",
  "NY JETS": "NYJ",
  "NEW YORK JETS": "NYJ",
  JETS: "NYJ",
  PHI: "PHI",
  PHILADELPHIA: "PHI",
  "PHILADELPHIA EAGLES": "PHI",
  EAGLES: "PHI",
  PIT: "PIT",
  PITTSBURGH: "PIT",
  "PITTSBURGH STEELERS": "PIT",
  STEELERS: "PIT",
  SF: "SF",
  SFO: "SF",
  "SAN FRANCISCO": "SF",
  "SAN FRANCISCO 49ERS": "SF",
  "49ERS": "SF",
  NINERS: "SF",
  SEA: "SEA",
  SEATTLE: "SEA",
  "SEATTLE SEAHAWKS": "SEA",
  SEAHAWKS: "SEA",
  TB: "TB",
  TBB: "TB",
  TAM: "TB",
  "TAMPA BAY": "TB",
  "TAMPA BAY BUCCANEERS": "TB",
  BUCCANEERS: "TB",
  BUCS: "TB",
  TEN: "TEN",
  TENNESSEE: "TEN",
  "TENNESSEE TITANS": "TEN",
  TITANS: "TEN",
  WAS: "WAS",
  WSH: "WAS",
  WASHINGTON: "WAS",
  "WASHINGTON COMMANDERS": "WAS",
  COMMANDERS: "WAS",
};

const NBA_ALIASES: Record<string, string> = {
  ATL: "ATL",
  ATLANTA: "ATL",
  "ATLANTA HAWKS": "ATL",
  HAWKS: "ATL",
  BOS: "BOS",
  BOSTON: "BOS",
  "BOSTON CELTICS": "BOS",
  CELTICS: "BOS",
  BKN: "BKN",
  BRK: "BKN",
  NJN: "BKN",
  BROOKLYN: "BKN",
  "BROOKLYN NETS": "BKN",
  NETS: "BKN",
  CHA: "CHA",
  CHO: "CHA",
  CHH: "CHA",
  CHARLOTTE: "CHA",
  "CHARLOTTE HORNETS": "CHA",
  HORNETS: "CHA",
  CHI: "CHI",
  CHICAGO: "CHI",
  "CHICAGO BULLS": "CHI",
  BULLS: "CHI",
  CLE: "CLE",
  CLEVELAND: "CLE",
  "CLEVELAND CAVALIERS": "CLE",
  CAVALIERS: "CLE",
  CAVS: "CLE",
  DAL: "DAL",
  DALLAS: "DAL",
  "DALLAS MAVERICKS": "DAL",
  MAVERICKS: "DAL",
  MAVS: "DAL",
  DEN: "DEN",
  DENVER: "DEN",
  "DENVER NUGGETS": "DEN",
  NUGGETS: "DEN",
  DET: "DET",
  DETROIT: "DET",
  "DETROIT PISTONS": "DET",
  PISTONS: "DET",
  GSW: "GSW",
  GS: "GSW",
  "GOLDEN STATE": "GSW",
  "GOLDEN STATE WARRIORS": "GSW",
  WARRIORS: "GSW",
  HOU: "HOU",
  HOUSTON: "HOU",
  "HOUSTON ROCKETS": "HOU",
  ROCKETS: "HOU",
  IND: "IND",
  INDIANA: "IND",
  "INDIANA PACERS": "IND",
  PACERS: "IND",
  LAC: "LAC",
  "LA CLIPPERS": "LAC",
  "LOS ANGELES CLIPPERS": "LAC",
  CLIPPERS: "LAC",
  LAL: "LAL",
  "LA LAKERS": "LAL",
  "LOS ANGELES LAKERS": "LAL",
  LAKERS: "LAL",
  MEM: "MEM",
  MEMPHIS: "MEM",
  "MEMPHIS GRIZZLIES": "MEM",
  GRIZZLIES: "MEM",
  MIA: "MIA",
  MIAMI: "MIA",
  "MIAMI HEAT": "MIA",
  HEAT: "MIA",
  MIL: "MIL",
  MILWAUKEE: "MIL",
  "MILWAUKEE BUCKS": "MIL",
  BUCKS: "MIL",
  MIN: "MIN",
  MINNESOTA: "MIN",
  "MINNESOTA TIMBERWOLVES": "MIN",
  TIMBERWOLVES: "MIN",
  WOLVES: "MIN",
  NOP: "NOP",
  NO: "NOP",
  NOH: "NOP",
  "NEW ORLEANS": "NOP",
  "NEW ORLEANS PELICANS": "NOP",
  PELICANS: "NOP",
  NYK: "NYK",
  NY: "NYK",
  "NY KNICKS": "NYK",
  "NEW YORK KNICKS": "NYK",
  KNICKS: "NYK",
  OKC: "OKC",
  "OKLAHOMA CITY": "OKC",
  "OKLAHOMA CITY THUNDER": "OKC",
  THUNDER: "OKC",
  ORL: "ORL",
  ORLANDO: "ORL",
  "ORLANDO MAGIC": "ORL",
  MAGIC: "ORL",
  PHI: "PHI",
  PHL: "PHI",
  PHILADELPHIA: "PHI",
  "PHILADELPHIA 76ERS": "PHI",
  "76ERS": "PHI",
  SIXERS: "PHI",
  PHX: "PHX",
  PHO: "PHX",
  PHOENIX: "PHX",
  "PHOENIX SUNS": "PHX",
  SUNS: "PHX",
  POR: "POR",
  PORTLAND: "POR",
  "PORTLAND TRAIL BLAZERS": "POR",
  "TRAIL BLAZERS": "POR",
  BLAZERS: "POR",
  SAC: "SAC",
  SACRAMENTO: "SAC",
  "SACRAMENTO KINGS": "SAC",
  KINGS: "SAC",
  SAS: "SAS",
  SA: "SAS",
  "SAN ANTONIO": "SAS",
  "SAN ANTONIO SPURS": "SAS",
  SPURS: "SAS",
  TOR: "TOR",
  TORONTO: "TOR",
  "TORONTO RAPTORS": "TOR",
  RAPTORS: "TOR",
  UTA: "UTA",
  UTH: "UTA",
  UTAH: "UTA",
  "UTAH JAZZ": "UTA",
  JAZZ: "UTA",
  WAS: "WAS",
  WSH: "WAS",
  WASHINGTON: "WAS",
  "WASHINGTON WIZARDS": "WAS",
  WIZARDS: "WAS",
};

const NHL_ALIASES: Record<string, string> = {
  ANA: "ANA",
  ANAHEIM: "ANA",
  "ANAHEIM DUCKS": "ANA",
  DUCKS: "ANA",
  BOS: "BOS",
  BOSTON: "BOS",
  "BOSTON BRUINS": "BOS",
  BRUINS: "BOS",
  BUF: "BUF",
  BUFFALO: "BUF",
  "BUFFALO SABRES": "BUF",
  SABRES: "BUF",
  CGY: "CGY",
  CAL: "CGY",
  CALGARY: "CGY",
  "CALGARY FLAMES": "CGY",
  FLAMES: "CGY",
  CAR: "CAR",
  CAROLINA: "CAR",
  "CAROLINA HURRICANES": "CAR",
  HURRICANES: "CAR",
  CHI: "CHI",
  CHICAGO: "CHI",
  "CHICAGO BLACKHAWKS": "CHI",
  BLACKHAWKS: "CHI",
  COL: "COL",
  COLORADO: "COL",
  "COLORADO AVALANCHE": "COL",
  AVALANCHE: "COL",
  CBJ: "CBJ",
  COLUMBUS: "CBJ",
  "COLUMBUS BLUE JACKETS": "CBJ",
  "BLUE JACKETS": "CBJ",
  DAL: "DAL",
  DALLAS: "DAL",
  "DALLAS STARS": "DAL",
  STARS: "DAL",
  DET: "DET",
  DETROIT: "DET",
  "DETROIT RED WINGS": "DET",
  "RED WINGS": "DET",
  EDM: "EDM",
  EDMONTON: "EDM",
  "EDMONTON OILERS": "EDM",
  OILERS: "EDM",
  FLA: "FLA",
  FLORIDA: "FLA",
  "FLORIDA PANTHERS": "FLA",
  PANTHERS: "FLA",
  LAK: "LAK",
  LA: "LAK",
  "LA KINGS": "LAK",
  "LOS ANGELES KINGS": "LAK",
  KINGS: "LAK",
  MIN: "MIN",
  MINNESOTA: "MIN",
  "MINNESOTA WILD": "MIN",
  WILD: "MIN",
  MTL: "MTL",
  MON: "MTL",
  MONTREAL: "MTL",
  "MONTREAL CANADIENS": "MTL",
  CANADIENS: "MTL",
  NSH: "NSH",
  NAS: "NSH",
  NASHVILLE: "NSH",
  "NASHVILLE PREDATORS": "NSH",
  PREDATORS: "NSH",
  NJD: "NJD",
  NJ: "NJD",
  "NEW JERSEY": "NJD",
  "NEW JERSEY DEVILS": "NJD",
  DEVILS: "NJD",
  NYI: "NYI",
  "NY ISLANDERS": "NYI",
  "NEW YORK ISLANDERS": "NYI",
  ISLANDERS: "NYI",
  NYR: "NYR",
  "NY RANGERS": "NYR",
  "NEW YORK RANGERS": "NYR",
  RANGERS: "NYR",
  OTT: "OTT",
  OTTAWA: "OTT",
  "OTTAWA SENATORS": "OTT",
  SENATORS: "OTT",
  PHI: "PHI",
  PHILADELPHIA: "PHI",
  "PHILADELPHIA FLYERS": "PHI",
  FLYERS: "PHI",
  PIT: "PIT",
  PITTSBURGH: "PIT",
  "PITTSBURGH PENGUINS": "PIT",
  PENGUINS: "PIT",
  SJS: "SJS",
  SJ: "SJS",
  "SAN JOSE": "SJS",
  "SAN JOSE SHARKS": "SJS",
  SHARKS: "SJS",
  SEA: "SEA",
  SEATTLE: "SEA",
  "SEATTLE KRAKEN": "SEA",
  KRAKEN: "SEA",
  STL: "STL",
  "ST LOUIS": "STL",
  "ST LOUIS BLUES": "STL",
  BLUES: "STL",
  TBL: "TBL",
  TB: "TBL",
  "TAMPA BAY": "TBL",
  "TAMPA BAY LIGHTNING": "TBL",
  LIGHTNING: "TBL",
  TOR: "TOR",
  TORONTO: "TOR",
  "TORONTO MAPLE LEAFS": "TOR",
  "MAPLE LEAFS": "TOR",
  UTA: "UTA",
  UTAH: "UTA",
  "UTAH HOCKEY CLUB": "UTA",
  "UTAH MAMMOTH": "UTA",
  VAN: "VAN",
  VANCOUVER: "VAN",
  "VANCOUVER CANUCKS": "VAN",
  CANUCKS: "VAN",
  VGK: "VGK",
  VEG: "VGK",
  VEGAS: "VGK",
  "VEGAS GOLDEN KNIGHTS": "VGK",
  "GOLDEN KNIGHTS": "VGK",
  WSH: "WSH",
  WAS: "WSH",
  WASHINGTON: "WSH",
  "WASHINGTON CAPITALS": "WSH",
  CAPITALS: "WSH",
  WPG: "WPG",
  WIN: "WPG",
  WINNIPEG: "WPG",
  "WINNIPEG JETS": "WPG",
  JETS: "WPG",
};

const MLB_ALIASES: Record<string, string> = {
  ARI: "ARI",
  AZ: "ARI",
  ARIZONA: "ARI",
  "ARIZONA DIAMONDBACKS": "ARI",
  DIAMONDBACKS: "ARI",
  DBACKS: "ARI",
  ATL: "ATL",
  ATLANTA: "ATL",
  "ATLANTA BRAVES": "ATL",
  BRAVES: "ATL",
  BAL: "BAL",
  BALTIMORE: "BAL",
  "BALTIMORE ORIOLES": "BAL",
  ORIOLES: "BAL",
  BOS: "BOS",
  BOSTON: "BOS",
  "BOSTON RED SOX": "BOS",
  "RED SOX": "BOS",
  CHC: "CHC",
  "CHI CUBS": "CHC",
  "CHICAGO CUBS": "CHC",
  CUBS: "CHC",
  CWS: "CWS",
  CHW: "CWS",
  "CHI WHITE SOX": "CWS",
  "CHICAGO WHITE SOX": "CWS",
  "WHITE SOX": "CWS",
  CIN: "CIN",
  CINCINNATI: "CIN",
  "CINCINNATI REDS": "CIN",
  REDS: "CIN",
  CLE: "CLE",
  CLEVELAND: "CLE",
  "CLEVELAND GUARDIANS": "CLE",
  GUARDIANS: "CLE",
  COL: "COL",
  COLORADO: "COL",
  "COLORADO ROCKIES": "COL",
  ROCKIES: "COL",
  DET: "DET",
  DETROIT: "DET",
  "DETROIT TIGERS": "DET",
  TIGERS: "DET",
  HOU: "HOU",
  HOUSTON: "HOU",
  "HOUSTON ASTROS": "HOU",
  ASTROS: "HOU",
  KC: "KC",
  KCR: "KC",
  "KANSAS CITY": "KC",
  "KANSAS CITY ROYALS": "KC",
  ROYALS: "KC",
  LAA: "LAA",
  "LA ANGELS": "LAA",
  "LOS ANGELES ANGELS": "LAA",
  ANGELS: "LAA",
  LAD: "LAD",
  LA: "LAD",
  "LA DODGERS": "LAD",
  "LOS ANGELES DODGERS": "LAD",
  DODGERS: "LAD",
  MIA: "MIA",
  MIAMI: "MIA",
  "MIAMI MARLINS": "MIA",
  MARLINS: "MIA",
  MIL: "MIL",
  MILWAUKEE: "MIL",
  "MILWAUKEE BREWERS": "MIL",
  BREWERS: "MIL",
  MIN: "MIN",
  MINNESOTA: "MIN",
  "MINNESOTA TWINS": "MIN",
  TWINS: "MIN",
  NYM: "NYM",
  "NY METS": "NYM",
  "NEW YORK METS": "NYM",
  METS: "NYM",
  NYY: "NYY",
  "NY YANKEES": "NYY",
  "NEW YORK YANKEES": "NYY",
  YANKEES: "NYY",
  ATH: "ATH",
  OAK: "ATH",
  ATHLETICS: "ATH",
  "OAKLAND ATHLETICS": "ATH",
  "SACRAMENTO ATHLETICS": "ATH",
  PHI: "PHI",
  PHILADELPHIA: "PHI",
  "PHILADELPHIA PHILLIES": "PHI",
  PHILLIES: "PHI",
  PIT: "PIT",
  PITTSBURGH: "PIT",
  "PITTSBURGH PIRATES": "PIT",
  PIRATES: "PIT",
  SD: "SD",
  SDP: "SD",
  "SAN DIEGO": "SD",
  "SAN DIEGO PADRES": "SD",
  PADRES: "SD",
  SF: "SF",
  SFG: "SF",
  "SAN FRANCISCO": "SF",
  "SAN FRANCISCO GIANTS": "SF",
  GIANTS: "SF",
  SEA: "SEA",
  SEATTLE: "SEA",
  "SEATTLE MARINERS": "SEA",
  MARINERS: "SEA",
  STL: "STL",
  "ST LOUIS": "STL",
  "ST LOUIS CARDINALS": "STL",
  CARDINALS: "STL",
  TB: "TB",
  TBR: "TB",
  "TAMPA BAY": "TB",
  "TAMPA BAY RAYS": "TB",
  RAYS: "TB",
  TEX: "TEX",
  TEXAS: "TEX",
  "TEXAS RANGERS": "TEX",
  RANGERS: "TEX",
  TOR: "TOR",
  TORONTO: "TOR",
  "TORONTO BLUE JAYS": "TOR",
  "BLUE JAYS": "TOR",
  WSH: "WSH",
  WAS: "WSH",
  WASHINGTON: "WSH",
  "WASHINGTON NATIONALS": "WSH",
  NATIONALS: "WSH",
};

const NCAA_ALIASES: Record<string, string> = {
  ALA: "ALA",
  BAMA: "ALA",
  ALABAMA: "ALA",
  "ALABAMA CRIMSON TIDE": "ALA",
  OSU: "OSU",
  "OHIO ST": "OSU",
  "OHIO STATE": "OSU",
  "OHIO STATE BUCKEYES": "OSU",
  UGA: "UGA",
  GEO: "UGA",
  GEORGIA: "UGA",
  "GEORGIA BULLDOGS": "UGA",
  MICH: "MICH",
  UM: "MICH",
  MICHIGAN: "MICH",
  "MICHIGAN WOLVERINES": "MICH",
  TEX: "TEX",
  TEXAS: "TEX",
  "TEXAS LONGHORNS": "TEX",
  ORE: "ORE",
  OREGON: "ORE",
  "OREGON DUCKS": "ORE",
  PSU: "PSU",
  "PENN ST": "PSU",
  "PENN STATE": "PSU",
  "PENN STATE NITTANY LIONS": "PSU",
  ND: "ND",
  "NOTRE DAME": "ND",
  "NOTRE DAME FIGHTING IRISH": "ND",
  CLEM: "CLEM",
  CLEMSON: "CLEM",
  "CLEMSON TIGERS": "CLEM",
  LSU: "LSU",
  "LSU TIGERS": "LSU",
  FLA: "FLA",
  UF: "FLA",
  FLORIDA: "FLA",
  "FLORIDA GATORS": "FLA",
  TENN: "TENN",
  TENNESSEE: "TENN",
  "TENNESSEE VOLUNTEERS": "TENN",
  OU: "OU",
  OKLA: "OU",
  OKLAHOMA: "OU",
  "OKLAHOMA SOONERS": "OU",
  USC: "USC",
  "USC TROJANS": "USC",
  "SOUTHERN CAL": "USC",
  UCLA: "UCLA",
  "UCLA BRUINS": "UCLA",
  MIA: "MIA",
  MIAMI: "MIA",
  "MIAMI HURRICANES": "MIA",
  FSU: "FSU",
  "FLORIDA ST": "FSU",
  "FLORIDA STATE": "FSU",
  "FLORIDA STATE SEMINOLES": "FSU",
  AUB: "AUB",
  AUBURN: "AUB",
  "AUBURN TIGERS": "AUB",
  TAMU: "TAMU",
  "TEXAS A AND M": "TAMU",
  "TEXAS A AND M AGGIES": "TAMU",
  MISS: "MISS",
  "OLE MISS": "MISS",
  "OLE MISS REBELS": "MISS",
  WIS: "WIS",
  WISC: "WIS",
  WISCONSIN: "WIS",
  "WISCONSIN BADGERS": "WIS",
  IOWA: "IOWA",
  "IOWA HAWKEYES": "IOWA",
  NEB: "NEB",
  NEBRASKA: "NEB",
  "NEBRASKA CORNHUSKERS": "NEB",
  WASH: "WASH",
  UW: "WASH",
  WASHINGTON: "WASH",
  "WASHINGTON HUSKIES": "WASH",
  UTAH: "UTAH",
  "UTAH UTES": "UTAH",
  KU: "KU",
  KAN: "KU",
  KANSAS: "KU",
  "KANSAS JAYHAWKS": "KU",
  KSU: "KSU",
  "KANSAS ST": "KSU",
  "KANSAS STATE": "KSU",
  "KANSAS STATE WILDCATS": "KSU",
  ISU: "ISU",
  "IOWA ST": "ISU",
  "IOWA STATE": "ISU",
  "IOWA STATE CYCLONES": "ISU",
  DUKE: "DUKE",
  "DUKE BLUE DEVILS": "DUKE",
  UNC: "UNC",
  "NORTH CAROLINA": "UNC",
  "NORTH CAROLINA TAR HEELS": "UNC",
  UK: "UK",
  KENTUCKY: "UK",
  "KENTUCKY WILDCARDS": "UK",
  "KENTUCKY WILDCATS": "UK",
  UCONN: "UCONN",
  CONN: "UCONN",
  CONNECTICUT: "UCONN",
  "UCONN HUSKIES": "UCONN",
  GONZ: "GONZ",
  GONZAGA: "GONZ",
  "GONZAGA BULLDOGS": "GONZ",
  PUR: "PUR",
  PURDUE: "PUR",
  "PURDUE BOILERMAKERS": "PUR",
  HOU: "HOU",
  HOUSTON: "HOU",
  "HOUSTON COUGARS": "HOU",
  ARIZ: "ARIZ",
  ARIZONA: "ARIZ",
  "ARIZONA WILDCATS": "ARIZ",
  BAY: "BAY",
  BAYLOR: "BAY",
  "BAYLOR BEARS": "BAY",
  CREI: "CREI",
  CREIGHTON: "CREI",
  "CREIGHTON BLUEJAYS": "CREI",
  MARQ: "MARQ",
  MARQUETTE: "MARQ",
  "MARQUETTE GOLDEN EAGLES": "MARQ",
  NOVA: "NOVA",
  VILLANOVA: "NOVA",
  "VILLANOVA WILDCATS": "NOVA",
  SJU: "SJU",
  "ST JOHNS": "SJU",
  "ST JOHNS RED STORM": "SJU",
  MSU: "MSU",
  "MICHIGAN ST": "MSU",
  "MICHIGAN STATE": "MSU",
  "MICHIGAN STATE SPARTANS": "MSU",
  IND: "IND",
  IU: "IND",
  INDIANA: "IND",
  "INDIANA HOOSIERS": "IND",
  ILL: "ILL",
  ILLINOIS: "ILL",
  "ILLINOIS FIGHTING ILLINI": "ILL",
  ARK: "ARK",
  ARKANSAS: "ARK",
  "ARKANSAS RAZORBACKS": "ARK",
  SCAR: "SCAR",
  "SOUTH CAROLINA": "SCAR",
  "SOUTH CAROLINA GAMECOCKS": "SCAR",
  MIZ: "MIZ",
  MIZZOU: "MIZ",
  MISSOURI: "MIZ",
  "MISSOURI TIGERS": "MIZ",
  BOISE: "BOISE",
  BSU: "BOISE",
  "BOISE ST": "BOISE",
  "BOISE STATE": "BOISE",
  "BOISE STATE BRONCOS": "BOISE",
  SMU: "SMU",
  "SMU MUSTANGS": "SMU",
  BYU: "BYU",
  "BYU COUGARS": "BYU",
  TCU: "TCU",
  "TCU HORNED FROGS": "TCU",
  WKU: "WKU",
  "W KENTUCKY": "WKU",
  "WESTERN KENTUCKY": "WKU",
  "WESTERN KENTUCKY HILLTOPPERS": "WKU",
  EKU: "EKU",
  "E KENTUCKY": "EKU",
  "EASTERN KENTUCKY": "EKU",
  NKU: "NKU",
  "N KENTUCKY": "NKU",
  "NORTHERN KENTUCKY": "NKU",
  EMU: "EMU",
  "E MICHIGAN": "EMU",
  "EASTERN MICHIGAN": "EMU",
  CMU: "CMU",
  "C MICHIGAN": "CMU",
  "CENTRAL MICHIGAN": "CMU",
  WMU: "WMU",
  "W MICHIGAN": "WMU",
  "WESTERN MICHIGAN": "WMU",
  NIU: "NIU",
  "N ILLINOIS": "NIU",
  "NORTHERN ILLINOIS": "NIU",
  SIU: "SIU",
  "S ILLINOIS": "SIU",
  "SOUTHERN ILLINOIS": "SIU",
  EIU: "EIU",
  "E ILLINOIS": "EIU",
  "EASTERN ILLINOIS": "EIU",
  WIU: "WIU",
  "W ILLINOIS": "WIU",
  "WESTERN ILLINOIS": "WIU",
  WVU: "WVU",
  "W VIRGINIA": "WVU",
  "WEST VIRGINIA": "WVU",
  "WEST VIRGINIA MOUNTAINEERS": "WVU",
  ECU: "ECU",
  "E CAROLINA": "ECU",
  "EAST CAROLINA": "ECU",
  WCU: "WCU",
  "W CAROLINA": "WCU",
  "WESTERN CAROLINA": "WCU",
  CCU: "CCU",
  "COASTAL CAROLINA": "CCU",
  USF: "USF",
  "S FLORIDA": "USF",
  "SOUTH FLORIDA": "USF",
  UCF: "UCF",
  "CENTRAL FLORIDA": "UCF",
  UNT: "UNT",
  "N TEXAS": "UNT",
  "NORTH TEXAS": "UNT",
  TXST: "TXST",
  "TEXAS ST": "TXST",
  "TEXAS STATE": "TXST",
  MTSU: "MTSU",
  "MIDDLE TENNESSEE": "MTSU",
  ETSU: "ETSU",
  "E TENNESSEE ST": "ETSU",
  "EAST TENNESSEE STATE": "ETSU",
  GASO: "GASO",
  "GEORGIA SOUTHERN": "GASO",
  GAST: "GAST",
  "GEORGIA ST": "GAST",
  "GEORGIA STATE": "GAST",
};

const LEAGUE_ALIAS_MAPS: Record<SupportedLeague, Record<string, string>> = {
  NFL: NFL_ALIASES,
  NBA: NBA_ALIASES,
  NHL: NHL_ALIASES,
  MLB: MLB_ALIASES,
  NCAAF: NCAA_ALIASES,
  NCAAB: NCAA_ALIASES,
};

export function normalizeLeague(rawLeague: string): SupportedLeague {
  const cleaned = cleanToken(rawLeague).replace(/\s+/g, "");
  const alias: Record<string, SupportedLeague> = {
    NFL: "NFL",
    NBA: "NBA",
    NHL: "NHL",
    MLB: "MLB",
    NCAAF: "NCAAF",
    CFB: "NCAAF",
    NCAAFOOTBALL: "NCAAF",
    NCAAB: "NCAAB",
    NCAAM: "NCAAB",
    CBB: "NCAAB",
    NCAABASKETBALL: "NCAAB",
  };
  const resolved = alias[cleaned];
  if (!resolved) {
    throw new Error(`Unsupported league for fixtureKey: ${rawLeague}`);
  }
  return resolved;
}

export function normalizeUtcDate(startTimeUtc: string | Date): string {
  if (typeof startTimeUtc === "string") {
    const trimmed = startTimeUtc.trim();
    if (/^\d{4}-\d{2}-\d{2}$/.test(trimmed)) {
      const check = new Date(`${trimmed}T00:00:00Z`);
      if (!Number.isNaN(check.getTime())) {
        return trimmed;
      }
    }
  }
  const parsed = startTimeUtc instanceof Date ? startTimeUtc : new Date(startTimeUtc);
  if (Number.isNaN(parsed.getTime())) {
    throw new Error(`Invalid startTimeUtc: ${String(startTimeUtc)}`);
  }
  return parsed.toISOString().slice(0, 10);
}

/**
 * Extracts a clean team token from venue-specific strings such as
 * Kalshi tickers (`KXNFLGAME-26NOV29KCBAL-KC`), parenthetical labels
 * (`KC (Chiefs)`), or dotted city prefixes (`L.A. Lakers`).
 */
function extractVenueTeamCandidates(rawTeam: string): string[] {
  const trimmed = rawTeam.trim();
  const candidates: string[] = [];

  // Kalshi-style ticker suffix e.g. KXNFLGAME-26NOV29KCBAL-KC
  const dashParts = trimmed.split("-");
  if (dashParts.length >= 3 && /^KX[A-Z0-9]+/i.test(dashParts[0] ?? "")) {
    const tail = dashParts[dashParts.length - 1];
    if (tail) candidates.push(cleanToken(tail));
  }

  // Parenthetical suffix or prefix e.g. "KC (Kansas City Chiefs)"
  const parenMatch = /^([^(]+)\(([^)]+)\)$/.exec(trimmed);
  if (parenMatch) {
    if (parenMatch[1]) candidates.push(cleanToken(parenMatch[1]));
    if (parenMatch[2]) candidates.push(cleanToken(parenMatch[2]));
  }

  const primary = cleanToken(trimmed);
  if (primary) candidates.push(primary);

  // Strip common "ST " vs "STATE " variations for college/pro lookup
  if (primary.includes(" STATE ")) {
    candidates.push(primary.replace(/\s+STATE\s+/g, " ST "));
  }
  if (primary.endsWith(" STATE")) {
    candidates.push(primary.replace(/\s+STATE$/, " ST"));
  }

  return Array.from(new Set(candidates.filter((c) => c.length > 0)));
}

const NCAA_DIRECTIONAL_PREFIXES = new Set([
  "N",
  "S",
  "E",
  "W",
  "C",
  "NORTH",
  "SOUTH",
  "EAST",
  "WEST",
  "NORTHERN",
  "SOUTHERN",
  "EASTERN",
  "WESTERN",
  "CENTRAL",
  "MIDDLE",
  "COASTAL",
]);

export function normalizeTeamIso(leagueRaw: string, rawTeam: string): string {
  const league = normalizeLeague(leagueRaw);
  const map = LEAGUE_ALIAS_MAPS[league];
  const candidates = extractVenueTeamCandidates(rawTeam);

  for (const candidate of candidates) {
    const direct = map[candidate];
    if (direct) return direct;
  }

  const isNcaa = league === "NCAAF" || league === "NCAAB";

  // Try matching last token or prefix tokens (e.g. "KC Chiefs" or "BUF Bills"),
  // never collapsing directional NCAA names (e.g. "W. Kentucky") onto the bare state flagship ("UK").
  for (const candidate of candidates) {
    const words = candidate.split(" ").filter((w) => w.length > 0);
    if (words.length >= 2) {
      const first = words[0];
      const last = words[words.length - 1];
      if (isNcaa && first && NCAA_DIRECTIONAL_PREFIXES.has(first)) {
        continue;
      }
      if (isNcaa && (last === "ST" || last === "STATE" || last === "TECH")) {
        continue;
      }
      if (first && map[first]) return map[first];
      if (last && map[last]) return map[last];
    }
  }

  // Deterministic normalized uppercase code fallback for unlisted NCAA programs
  if (league === "NCAAF" || league === "NCAAB") {
    const primary = candidates[0];
    if (primary && primary.length >= 2) {
      const compact = primary.replace(/\s+/g, "");
      return compact.slice(0, 8);
    }
  }

  throw new Error(`Unknown ${league} team identifier: ${rawTeam}`);
}

export function buildFixtureKey(input: FixtureKeyInput): string {
  const league = normalizeLeague(input.league);
  const dateUtc = normalizeUtcDate(input.startTimeUtc);
  const awayIso = normalizeTeamIso(league, input.awayTeam);
  const homeIso = normalizeTeamIso(league, input.homeTeam);
  if (awayIso === homeIso) {
    throw new Error(
      `Away and home team resolved to identical ISO (${awayIso}) for ${league} on ${dateUtc}`,
    );
  }
  return `${league}|${dateUtc}|${awayIso}|${homeIso}`;
}

export function parseFixtureKey(fixtureKey: string): ParsedFixtureKey {
  const parts = fixtureKey.split("|");
  if (parts.length !== 4) {
    throw new Error(`Invalid fixtureKey format: ${fixtureKey}`);
  }
  const [leagueRaw, dateRaw, awayRaw, homeRaw] = parts;
  if (!leagueRaw || !dateRaw || !awayRaw || !homeRaw) {
    throw new Error(`Invalid fixtureKey segments: ${fixtureKey}`);
  }
  const league = normalizeLeague(leagueRaw);
  const dateUtc = normalizeUtcDate(dateRaw);
  return {
    fixtureKey: `${league}|${dateUtc}|${awayRaw}|${homeRaw}`,
    league,
    dateUtc,
    awayIso: awayRaw,
    homeIso: homeRaw,
  };
}

export function classifyVenue(rawVenue: string): VenueClassification {
  const cleanedKey = rawVenue.trim().toLowerCase().replace(/\s+/g, " ");
  const venueNormalized =
    VENUE_ALIASES[cleanedKey] ?? cleanedKey.replace(/[^a-z0-9_-]/g, "");

  if (
    venueNormalized === "polymarket" ||
    venueNormalized.startsWith("polymarket")
  ) {
    return {
      venueNormalized: "polymarket",
      cleared: false,
      complianceHold: true,
      complianceReason: "COMPLIANCE_HOLD_POLYMARKET",
    };
  }

  if (CLEARED_VENUE_SET.has(venueNormalized)) {
    return {
      venueNormalized,
      cleared: true,
      complianceHold: false,
    };
  }

  return {
    venueNormalized: venueNormalized || "unknown",
    cleared: false,
    complianceHold: true,
    complianceReason: `COMPLIANCE_HOLD_UNREGISTERED_VENUE:${venueNormalized || "unknown"}`,
  };
}

export function assertVenueCleared(classification: VenueClassification): void {
  if (!classification.cleared || classification.complianceHold) {
    throw new Error(
      `Compliance hold blocked venue "${classification.venueNormalized}": ${classification.complianceReason ?? "not cleared"}`,
    );
  }
}

export function normalizeMarketKey(marketType: string): string {
  const cleaned = marketType
    .trim()
    .toLowerCase()
    .replace(/[\s-]+/g, "_");
  const aliases: Record<string, string> = {
    h2h: "moneyline",
    ml: "moneyline",
    money_line: "moneyline",
    moneyline: "moneyline",
    spreads: "spread",
    spread: "spread",
    point_spread: "spread",
    totals: "total",
    total: "total",
    over_under: "total",
  };
  return aliases[cleaned] ?? cleaned;
}

export function normalizeLineKey(line: number | null | undefined): string {
  if (line === null || line === undefined || Number.isNaN(line)) {
    return "NONE";
  }
  return Number(line).toFixed(2).replace(/\.00$/, ".0");
}

export function normalizeSelectionKey(
  league: SupportedLeague,
  awayIso: string,
  homeIso: string,
  rawSelection: string,
): string {
  const cleaned = cleanToken(rawSelection);
  if (cleaned === "AWAY") return awayIso;
  if (cleaned === "HOME") return homeIso;
  if (cleaned === "OVER" || cleaned === "O") return "OVER";
  if (cleaned === "UNDER" || cleaned === "U") return "UNDER";
  if (cleaned === "YES" || cleaned === "NO" || cleaned === "DRAW") {
    return cleaned;
  }

  try {
    const teamIso = normalizeTeamIso(league, rawSelection);
    if (teamIso === awayIso || teamIso === homeIso) {
      return teamIso;
    }
  } catch {
    // Non-team selection (e.g. player prop selection string) falls through cleanly.
  }

  return cleaned.replace(/\s+/g, "_");
}

export function classifyVenueQuote(quote: RawVenueQuote): ClassifiedVenueQuote {
  const league = normalizeLeague(quote.league);
  const dateUtc = normalizeUtcDate(quote.startTimeUtc);
  const awayIso = normalizeTeamIso(league, quote.awayTeam);
  const homeIso = normalizeTeamIso(league, quote.homeTeam);
  const fixtureKey = buildFixtureKey({
    league,
    startTimeUtc: dateUtc,
    awayTeam: awayIso,
    homeTeam: homeIso,
  });

  const classification = classifyVenue(quote.venue);
  const marketKey = normalizeMarketKey(quote.marketType);
  const lineKey = normalizeLineKey(quote.line);
  const selectionKey = normalizeSelectionKey(
    league,
    awayIso,
    homeIso,
    quote.selection,
  );

  return {
    ...quote,
    fixtureKey,
    league,
    dateUtc,
    awayIso,
    homeIso,
    marketKey,
    lineKey,
    selectionKey,
    venueNormalized: classification.venueNormalized,
    cleared: classification.cleared,
    complianceHold: classification.complianceHold,
    complianceReason: classification.complianceReason,
  };
}

function quoteTimestampMs(q: RawVenueQuote): number {
  const d = q.timestampUtc instanceof Date ? q.timestampUtc : new Date(q.timestampUtc);
  return Number.isNaN(d.getTime()) ? 0 : d.getTime();
}

/**
 * Joins raw quotes across cleared venues into canonical market buckets keyed by
 * `${fixtureKey}|${marketKey}|${lineKey}`.
 *
 * Any quote from `polymarket` (or any unregistered venue) is marked
 * `cleared: false, complianceHold: true`, quarantined into `complianceHeld`,
 * and strictly excluded from all joined pricing buckets.
 */
export function joinCrossVenueQuotes(
  quotes: RawVenueQuote[],
): CrossVenueJoinResult {
  const marketMap = new Map<string, JoinedVenueMarket>();
  const complianceHeld: ClassifiedVenueQuote[] = [];

  for (const raw of quotes) {
    const classified = classifyVenueQuote(raw);
    if (!classified.cleared || classified.complianceHold) {
      complianceHeld.push(classified);
      continue;
    }

    const joinKey = `${classified.fixtureKey}|${classified.marketKey}|${classified.lineKey}`;
    let bucket = marketMap.get(joinKey);
    if (!bucket) {
      bucket = {
        joinKey,
        fixtureKey: classified.fixtureKey,
        league: classified.league,
        dateUtc: classified.dateUtc,
        awayIso: classified.awayIso,
        homeIso: classified.homeIso,
        marketKey: classified.marketKey,
        lineKey: classified.lineKey,
        line:
          classified.line === undefined || classified.line === null
            ? null
            : Number(classified.line),
        quotesBySelection: {},
        clearedQuotes: [],
      };
      marketMap.set(joinKey, bucket);
    }

    bucket.clearedQuotes.push(classified);
    const byVenue = (bucket.quotesBySelection[classified.selectionKey] ??= {});
    const existing = byVenue[classified.venueNormalized];
    if (!existing || quoteTimestampMs(classified) >= quoteTimestampMs(existing)) {
      byVenue[classified.venueNormalized] = classified;
    }
  }

  return {
    markets: Array.from(marketMap.values()),
    complianceHeld,
  };
}
