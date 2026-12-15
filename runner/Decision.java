import forge.*; import forge.ai.*; import forge.deck.*; import forge.game.*; import forge.game.player.*;
import forge.util.*; import java.io.File; import java.nio.file.*; import java.util.*; import java.util.concurrent.*;
/** Decision tests (EXPERIMENTS.md, layer 2): replay saved decision points and record what the AI does with them.
 *  A decision point is a game state written by Run -Dsisko.dumpStates at the start of the tested deck's first main phase
 *  (Forge game-state text with "# tested=pN"). From it the tested seat plays its main phase with this process's AI
 *  settings (opponents: -Dsisko.oppMc, as in experiments); the decision is what it did there: the spells and abilities it
 *  put on the stack and the land it played, in order, until its main phase ended.
 *
 *  java ... Decision RES out.tsv state1 [state2 ...]   -> one line per state:
 *     state<TAB>first action<TAB>all actions (" | ")<TAB>milliseconds
 *  "first action" is the first spell or ability (lands ignored) or "nothing". -Ddec.repeat=N plays each state N times
 *  with different seeds (lines carry "#k"). */
public class Decision {
  public static void main(String[] a) throws Exception {
    Scenario.init(a[0]);
    final int repeat=Integer.getInteger("dec.repeat",1);
    try(var out=new java.io.PrintWriter(new java.io.FileWriter(a[1]))){
      for(int i=2;i<a.length;i++) for(int r=0;r<repeat;r++){
        String name=new File(a[i]).getName().replace(".state","")+(repeat>1?"#"+r:"");
        long t0=System.currentTimeMillis(); String[] res;
        try{ res=probe(Files.readAllLines(Paths.get(a[i])), 5000+r); }catch(Throwable t){
          Throwable c=t; while(c.getCause()!=null && c.getCause()!=c) c=c.getCause();   // the root cause, not the wrappers
          res=new String[]{"ERROR","error: "+c}; System.err.println("decision point "+name+":"); t.printStackTrace(); }
        out.println(name+"\t"+res[0]+"\t"+res[1]+"\t"+(System.currentTimeMillis()-t0)); out.flush();
      }
    }
    System.exit(0);
  }

  /** {first action, all actions} of the tested seat's main phase from this state */
  static String[] probe(List<String> lines, long seed) throws Exception {
    int tested=0, np=4; List<String> state=new ArrayList<>();
    for(String l:lines){ String t=l.trim(); if(t.isEmpty()) continue;
      if(t.startsWith("# tested=p")) tested=Integer.parseInt(t.substring(10).trim());
      else if(t.startsWith("# players=")) np=Integer.parseInt(t.substring(10).trim());
      else if(!t.startsWith("#")) state.add(t); }
    MyRandom.setRandom(new Random(seed));
    GameRules rules=new GameRules(GameType.Commander); rules.setAppliedVariants(EnumSet.of(GameType.Commander)); rules.setSimTimeout(300);
    List<RegisteredPlayer> pp=new ArrayList<>();
    for(int j=0;j<np;j++){
      Deck d=new Deck("p"+j); d.getOrCreate(DeckSection.Commander).add("Kozilek, the Great Distortion",1); d.getMain().add("Wastes",99);
      RegisteredPlayer rp=RegisteredPlayer.forCommander(d); LobbyPlayerAi lp=new LobbyPlayerAi("p"+j,null);
      lp.setAiProfile(j==tested ? System.getProperty("sisko.profile","Default") : System.getProperty("sisko.oppProfile","Default")); rp.setPlayer(lp); pp.add(rp); }
    Match mc=new Match(rules,pp,"D"); Game game=mc.createGame(); game.setNoGUIUser();
    final String me="p"+tested;
    game.AI_FLAT_MONTE_CARLO_MAX = "max".equals(System.getProperty("sisko.mc","off"));
    for(Player pl:game.getPlayers()) if(pl.getController() instanceof PlayerControllerAi){
      String m=pl.getName().equals(me) ? System.getProperty("sisko.mc","off") : System.getProperty("sisko.oppMc","off");
      ((PlayerControllerAi)pl.getController()).getAi().setFlatMonteCarloOverride(!m.equals("off")); }
    GameState gs=new GameState(); gs.parse(state);
    final java.lang.reflect.Method apply=GameState.class.getDeclaredMethod("applyGameOnThread", Game.class); apply.setAccessible(true);
    final boolean[] started={false}, done={false};
    // the decision is over when the tested seat's first main phase ends
    game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void ph(forge.game.event.GameEventTurnPhase e){
      if(!started[0] || done[0]) return;
      var h=game.getPhaseHandler(); if(h.getPhase()!=forge.game.phase.PhaseType.MAIN1){ done[0]=true; try{ game.setGameOver(GameEndReason.Draw);}catch(Throwable x){} } } });
    ExecutorService ex=Executors.newSingleThreadExecutor();
    Future<?> f=ex.submit(()->mc.startGame(game, ()->{ try{ apply.invoke(gs, game); }catch(Exception x){ throw new RuntimeException(x); } started[0]=true; }));
    try{ f.get(Integer.getInteger("dec.seconds",120),TimeUnit.SECONDS); }catch(TimeoutException te){ try{ game.setGameOver(GameEndReason.Draw);}catch(Throwable x){} return new String[]{"TIMEOUT","timed out"}; }
    finally{ ex.shutdownNow(); }
    List<String> acts=new ArrayList<>(); String first="nothing";
    var L=game.getGameLog().getLogEntries(null); Collections.reverse(L);
    for(var e:L){ String m=e.message(); if(!m.startsWith(me+" ")) continue;
      if(e.type()==forge.game.GameLogEntryType.STACK_ADD){ String act=m.substring(me.length()+1).replaceAll(" \\(\\d+\\)",""); acts.add(act); if(first.equals("nothing") && (act.startsWith("cast ") || act.startsWith("activated "))) first=act.replaceAll(" targeting .*","");   /* triggers are not choices */ }
      else if(e.type()==forge.game.GameLogEntryType.LAND){ acts.add(m.substring(me.length()+1).replaceAll(" \\(\\d+\\)","")); } }
    return new String[]{first, String.join(" | ", acts)};
  }
}
