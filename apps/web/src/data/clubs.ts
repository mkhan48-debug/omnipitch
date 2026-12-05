export interface ClubPreset {
  name: string;
  short: string;
  competition: string;
  country: string;
  colors: readonly [string, string];
}

export const clubPresets: ClubPreset[] = [
  {name:'AFC Bournemouth',short:'BOU',competition:'Premier League 2026/27',country:'England',colors:['#d71920','#111111']},
  {name:'Arsenal',short:'ARS',competition:'Premier League 2026/27',country:'England',colors:['#db0007','#f5f5f5']},
  {name:'Aston Villa',short:'AVL',competition:'Premier League 2026/27',country:'England',colors:['#670e36','#95bfe5']},
  {name:'Brentford',short:'BRE',competition:'Premier League 2026/27',country:'England',colors:['#e30613','#f5f5f5']},
  {name:'Brighton & Hove Albion',short:'BHA',competition:'Premier League 2026/27',country:'England',colors:['#0057b8','#ffffff']},
  {name:'Chelsea',short:'CHE',competition:'Premier League 2026/27',country:'England',colors:['#034694','#ffffff']},
  {name:'Coventry City',short:'COV',competition:'Premier League 2026/27',country:'England',colors:['#59cbe8','#102b4e']},
  {name:'Crystal Palace',short:'CRY',competition:'Premier League 2026/27',country:'England',colors:['#1b458f','#c4122e']},
  {name:'Everton',short:'EVE',competition:'Premier League 2026/27',country:'England',colors:['#003399','#ffffff']},
  {name:'Fulham',short:'FUL',competition:'Premier League 2026/27',country:'England',colors:['#ffffff','#111111']},
  {name:'Hull City',short:'HUL',competition:'Premier League 2026/27',country:'England',colors:['#f5a12d','#111111']},
  {name:'Ipswich Town',short:'IPS',competition:'Premier League 2026/27',country:'England',colors:['#0044aa','#ffffff']},
  {name:'Leeds United',short:'LEE',competition:'Premier League 2026/27',country:'England',colors:['#ffcd00','#1d428a']},
  {name:'Liverpool',short:'LIV',competition:'Premier League 2026/27',country:'England',colors:['#c8102e','#00b2a9']},
  {name:'Manchester City',short:'MCI',competition:'Premier League 2026/27',country:'England',colors:['#6cabdd','#ffffff']},
  {name:'Manchester United',short:'MUN',competition:'Premier League 2026/27',country:'England',colors:['#da291c','#fbe122']},
  {name:'Newcastle United',short:'NEW',competition:'Premier League 2026/27',country:'England',colors:['#111111','#ffffff']},
  {name:'Nottingham Forest',short:'NFO',competition:'Premier League 2026/27',country:'England',colors:['#dd0000','#ffffff']},
  {name:'Sunderland',short:'SUN',competition:'Premier League 2026/27',country:'England',colors:['#eb172b','#ffffff']},
  {name:'Tottenham Hotspur',short:'TOT',competition:'Premier League 2026/27',country:'England',colors:['#132257','#ffffff']},
  {name:'FC Barcelona',short:'BAR',competition:'LaLiga',country:'Spain',colors:['#004d98','#a50044']},
  {name:'Real Madrid CF',short:'RMA',competition:'LaLiga',country:'Spain',colors:['#ffffff','#febd11']},
  {name:'Paris Saint-Germain',short:'PSG',competition:'Ligue 1',country:'France',colors:['#004170','#da291c']},
  {name:'FC Bayern München',short:'FCB',competition:'Bundesliga',country:'Germany',colors:['#dc052d','#0066b2']},
  {name:'Juventus',short:'JUV',competition:'Serie A',country:'Italy',colors:['#111111','#ffffff']},
  {name:'Inter Milan',short:'INT',competition:'Serie A',country:'Italy',colors:['#00529f','#111111']}
];
