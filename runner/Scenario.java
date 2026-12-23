import forge.*; import forge.ai.*; import forge.deck.*; import forge.game.*; import forge.game.player.*;
import forge.util.*; import java.io.File; import java.nio.file.*; import java.util.*; import java.util.concurrent.*;
/** Scenario tests (EXPERIMENTS.md, layer 1): a fixed board, hands and life totals in Forge's game-state format, then the
 *  AI plays on for a set number of turns and we check what it did. One file per scenario (scenarios/*.scn):
 *
 *    # what this checks, in words
 *    [expect]
 *    players=4                  (2-4; p0 is the AI under test, the others are opponents)
 *    turns=1                    (turns to play from the start; default 1)
 *    cast=Heroic Intervention   (p0 must cast it; repeat the line for more)
 *    notcast=Teferi's Protection (p0 must not cast it)
 *    has=p0:battlefield:Craterhoof Behemoth   /  hasnot=p1:battlefield:Grizzly Bears   /  lost=p1  /  alive=p0
 *    order=Guttersnipe<Preordain  (p0 casts both, the first before the second)
 *    attack=Serra Angel  /  noattack=Serra Angel   (p0 does / does not attack with it)
 *    known=gap                  (a behaviour we know the AI lacks: reported as GAP, not counted as a failure)
 *    [state]
 *    turn=5
 *    activeplayer=p0
 *    activephase=MAIN1
 *    p0life=40
 *    p0hand=...;...   p0battlefield=...   p1battlefield=...   (Forge GameState keys: p0..p3)
 *
 *  java ... Scenario RES scenarios/a.scn [more.scn ...]  ->  one line per scenario: "SCN PASS name" / "SCN FAIL name: why";
 *  exit code 1 if any failed. Runs each scenario -Dscn.repeat times (default 3, different seeds): every run must pass. */
public class Scenario {
  public static void main(String[] a) throws Exception {
    String res=a[0]; init(res);
    int fails=0, gaps=0; final int repeat=Integer.getInteger("scn.repeat",3);
    for(int i=1;i<a.length;i++){
      String name=new File(a[i]).getName().replace(".scn","");
      boolean gap=Files.readAllLines(Paths.get(a[i])).stream().anyMatch(l->l.trim().replace(" ","").equalsIgnoreCase("known=gap"));
      String why=null;
      for(int r=0;r<repeat && why==null;r++){
        try{ why=runOne(Files.readAllLines(Paths.get(a[i])), 1000+r); }catch(Throwable t){ why="error: "+t; t.printStackTrace(); }
        if(why!=null && repeat>1) why=why+" (run "+(r+1)+" of "+repeat+")";
      }
      if(gap){ System.out.println(why==null ? "SCN FIXED "+name+" (marked as a known gap, now passes: remove known=gap)" : "SCN GAP "+name+": "+why); gaps++; if(why!=null) System.out.print(lastLog); continue; }
      System.out.println(why==null ? "SCN PASS "+name : "SCN FAIL "+name+": "+why);
      if(why!=null) System.out.print(lastLog);
      if(why!=null) fails++;
    }
    System.out.println("SCN SUMMARY "+(a.length-1-fails-gaps)+" passed, "+fails+" failed, "+gaps+" known gaps");
    System.exit(fails==0?0:1);
  }

  /** Forge's static card data, AI profiles and card lists (once per process) */
  static void init(String res) throws Exception {
    // card picture folders: never used headless, but Forge looks a card's picture up when it makes the card from a
    // state (and in rollouts); unset, that throws (NullPointerException in ImageKeys.getSetFolder, Dec 15, 2026)
    { String t=Files.createTempDirectory("pics").toString(); ImageKeys.initializeDirs(t, new HashMap<>(), t, t, t, t, t, t, t); }
    Lang.createInstance("en-US");
    try { Localizer.getInstance().initialize("en-US", res+"/languages"); } catch(Throwable t){ System.err.println("loc "+t); }
    { var contents = FileSection.parseSections(FileUtil.readFile(res+"/lists/TypeLists.txt"));
      for (String s: contents.keySet()) forge.card.CardType.Helper.parseTypes(s, contents.get(s));
      forge.card.CardType.Constant.LOADED.set();
      for (String s: FileUtil.readFile(res+"/lists/NonStackingKWList.txt")) if (s.length()>1) forge.game.card.CardUtil.NON_STACKING_LIST.add(s); }
    new StaticData(new CardStorageReader(res+"/cardsfolder",null,false), new CardStorageReader(res+"/tokenscripts",null,false), null,null,
       res+"/editions", Files.createTempDirectory("ce").toString(), res+"/blockdata", res+"/setlookup", "Latest Art All Editions", true,false,false,false,null);
    AiProfileUtil.loadAllProfiles(res+"/ai");
    final String LD=res+"/lists/";
    forge.ai.simulation.AiCardLists.configure(() -> FileUtil.readFile(LD+"ai-card-roles.txt"), () -> FileUtil.readFile(LD+"commander-bracket-combos.txt"), () -> FileUtil.readFile(LD+"ai-commander-combos.txt"));
  }

  /** null = passed, else why it failed */
  static String runOne(List<String> lines, long seed) throws Exception {
    Map<String,List<String>> exp=new HashMap<>(); List<String> state=new ArrayList<>(); String sec="";
    for(String l:lines){ String t=l.trim(); if(t.isEmpty()||t.startsWith("#")) continue;
      if(t.startsWith("[")){ sec=t.toLowerCase(); continue; }
      if(sec.equals("[expect]")){ int k=t.indexOf('='); if(k>0) exp.computeIfAbsent(t.substring(0,k).trim().toLowerCase(),x->new ArrayList<>()).add(t.substring(k+1).trim()); }
      else if(sec.equals("[state]")) state.add(t); }
    final int np=Integer.parseInt(exp.getOrDefault("players",List.of("4")).get(0)), turns=Integer.parseInt(exp.getOrDefault("turns",List.of("1")).get(0));
    MyRandom.setRandom(new Random(seed));
    GameRules rules=new GameRules(GameType.Commander); rules.setAppliedVariants(EnumSet.of(GameType.Commander)); rules.setSimTimeout(300);
    List<RegisteredPlayer> pp=new ArrayList<>();
    for(int j=0;j<np;j++){
      // placeholder decks: the state below replaces every zone that matters; the library is Wastes unless the state sets one
      Deck d=new Deck("p"+j); d.getOrCreate(DeckSection.Commander).add("Kozilek, the Great Distortion",1); d.getMain().add("Wastes",99);
      RegisteredPlayer rp=RegisteredPlayer.forCommander(d); LobbyPlayerAi lp=new LobbyPlayerAi("p"+j,null);
      lp.setAiProfile(j==0 ? System.getProperty("sisko.profile","Default") : System.getProperty("sisko.oppProfile","Default")); rp.setPlayer(lp); pp.add(rp); }
    Match mc=new Match(rules,pp,"S"); Game game=mc.createGame(); game.setNoGUIUser();
    for(Player pl:game.getPlayers()) if(pl.getController() instanceof PlayerControllerAi){
      String m=pl.getName().equals("p0") ? System.getProperty("sisko.mc","off") : System.getProperty("sisko.oppMc","off");
      ((PlayerControllerAi)pl.getController()).getAi().setFlatMonteCarloOverride(!m.equals("off")); }
    // Forge applies a state only if it names every player,
    // and every player needs a life total (Forge's default is -1, an instant loss)
    for(int j=0;j<np;j++){ final String pre="p"+j+"life="; if(state.stream().noneMatch(l->l.toLowerCase().replace(" ","").startsWith(pre))) state.add(pre+"40"); }
    final int stateTurn=state.stream().filter(l->l.toLowerCase().startsWith("turn=")).map(l->Integer.parseInt(l.substring(5).trim())).findFirst().orElse(1);
    GameState gs=new GameState(); gs.parse(state);
    final int[] start={-1}; final boolean[] done={false};
    game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void tb(forge.game.event.GameEventTurnBegan e){
      int t=game.getPhaseHandler().getTurn(); if(start[0]<0) return;
      if(!done[0] && t>=start[0]+turns){ done[0]=true; try{ game.setGameOver(GameEndReason.Draw);}catch(Throwable x){} } } });
    ExecutorService ex=Executors.newSingleThreadExecutor();
    // apply the state on the game thread itself, synchronously: applyToGame() hands it to another thread, which then
    // races the game loop (ConcurrentModificationException in Tracker.unfreeze, Dec 15, 2026)
    final java.lang.reflect.Method apply=GameState.class.getDeclaredMethod("applyGameOnThread", Game.class); apply.setAccessible(true);
    Future<?> f=ex.submit(()->mc.startGame(game, ()->{ try{ apply.invoke(gs, game); }catch(Exception x){ throw new RuntimeException(x); } start[0]=stateTurn; }));
    try{ f.get(Integer.getInteger("scn.seconds",240),TimeUnit.SECONDS); }catch(TimeoutException te){ try{ game.setGameOver(GameEndReason.Draw);}catch(Throwable x){} return "timed out"; }
    finally{ ex.shutdownNow(); }
    { var L=game.getGameLog().getLogEntries(null); Collections.reverse(L); StringBuilder sb=new StringBuilder();
      sb.append("  played from turn ").append(start[0]).append(" to turn ").append(game.getPhaseHandler().getTurn()).append(", game log:\n");
      for(var e:L) if(e.type()!=forge.game.GameLogEntryType.MULLIGAN && e.type()!=forge.game.GameLogEntryType.PHASE) sb.append("  | ").append(e.message()).append('\n');
      lastLog=sb.toString(); }
    // what p0 cast: the game log's stack entries ("p0 cast X ...")
    List<String> cast=new ArrayList<>();
    for(var e:game.getGameLog().getLogEntries(null)){ if(e.type()!=forge.game.GameLogEntryType.STACK_ADD) continue; String m=e.message(); if(m.startsWith("p0 ")) cast.add(m); }
    for(String c:exp.getOrDefault("cast",List.of())) if(cast.stream().noneMatch(m->m.contains(c))) return "did not cast "+c+" (cast: "+shortList(cast)+")";
    for(String c:exp.getOrDefault("notcast",List.of())) if(cast.stream().anyMatch(m->m.contains(c))) return "cast "+c;
    for(String h:exp.getOrDefault("has",List.of())) if(!zoneHas(game,h)) return "missing "+h;
    for(String h:exp.getOrDefault("hasnot",List.of())) if(zoneHas(game,h)) return "unexpected "+h;
    for(String o:exp.getOrDefault("order",List.of())){ String[] ab=o.split("<",2); int ia=-1, ib=-1;
      // the game log lists newest first: a spell's first cast has its highest index
      for(int k=0;k<cast.size();k++){ if(cast.get(k).contains(ab[0].trim())) ia=k; if(cast.get(k).contains(ab[1].trim())) ib=k; }
      if(ia<0||ib<0) return "order "+o+": not both cast (cast: "+shortList(cast)+")"; if(ia<ib) return "order "+o+": cast in the other order"; }
    List<String> att=new ArrayList<>();
    for(var e:game.getGameLog().getLogEntries(null)){ if(e.type()!=forge.game.GameLogEntryType.COMBAT) continue; String m=e.message(); if(m.startsWith("p0 assigned")) att.add(m); }
    for(String c:exp.getOrDefault("attack",List.of())) if(att.stream().noneMatch(m->m.contains(c))) return "did not attack with "+c+" ("+shortList(att)+")";
    for(String c:exp.getOrDefault("noattack",List.of())) if(att.stream().anyMatch(m->m.contains(c))) return "attacked with "+c+" ("+shortList(att)+")";
    for(String w:exp.getOrDefault("alive",List.of())) if(game.getRegisteredPlayers().stream().anyMatch(x->x.getName().equals(w)&&x.hasLost())) return w+" lost";
    for(String w:exp.getOrDefault("lost",List.of())) if(game.getRegisteredPlayers().stream().noneMatch(x->x.getName().equals(w)&&x.hasLost())) return w+" did not lose";
    return null;
  }
  static boolean zoneHas(Game game,String spec){
    String[] p=spec.split(":",3); Player pl=game.getRegisteredPlayers().stream().filter(x->x.getName().equals(p[0])).findFirst().orElse(null);
    if(pl==null) return false; forge.game.zone.ZoneType z=forge.game.zone.ZoneType.smartValueOf(p[1]);
    return pl.getCardsIn(z).stream().anyMatch(c->c.getName().equals(p[2]));
  }
  static String lastLog="";
  static String shortList(List<String> l){ String s=String.join(" | ",l); return s.length()>300?s.substring(0,300)+"…":s.isEmpty()?"nothing":s; }
}
