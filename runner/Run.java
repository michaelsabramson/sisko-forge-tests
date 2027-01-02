import forge.*; import forge.ai.*; import forge.deck.*; import forge.deck.io.DeckSerializer; import forge.game.*; import forge.game.player.*;
import forge.util.*; import java.io.File; import java.util.*; import java.util.concurrent.*;
public class Run {
  /** the tested deck's cards reached in the last full-deck game (-Dsisko.blankReached) */
  // -Dsisko.stateLog v5 (Dec 21, holding interaction): what kind of instant-speed option a spell or ability is
  static String holdType(forge.game.spellability.SpellAbility sa, forge.game.card.Card c){
    if(c!=null && sa!=null && sa.isSpell() && c.isPermanent()) return c.isCreature()?"flashcreature":"flashperm";
    for(var s=sa; s!=null; s=s.getSubAbility()){ var a=s.getApi(); if(a==null) continue;
      switch(a){
        case Counter: return "counter";
        case Destroy: case DestroyAll: case DealDamage: case DamageAll: case Sacrifice: case SacrificeAll: return "removal";
        case ChangeZone: case ChangeZoneAll: { String o=s.getParamOrDefault("Origin",""); if(o.contains("Battlefield")) return "removal"; if(o.contains("Library")) return "draw"; break; }
        case Pump: case PumpAll: case Protection: case ProtectionAll: case Regenerate: case Phases: return "protect";
        case Draw: case Dig: return "draw";
        case Fog: case PreventDamage: return "fog";
        case Token: return "token";
        default: break; } }
    return "other";
  }
  static final java.util.Map<String,Integer> GY_FOCUS=new java.util.concurrent.ConcurrentHashMap<>();
  /** Does the card use the graveyard: moves or casts cards from a graveyard (reanimation, regrowth, flashback-style
   *  keywords), or triggers on cards going to the graveyard? */
  static boolean usesGraveyard(forge.game.card.Card c){
    for(var k:new forge.game.keyword.Keyword[]{forge.game.keyword.Keyword.FLASHBACK,forge.game.keyword.Keyword.ESCAPE,forge.game.keyword.Keyword.UNEARTH,forge.game.keyword.Keyword.EMBALM,forge.game.keyword.Keyword.ETERNALIZE,forge.game.keyword.Keyword.JUMP_START,forge.game.keyword.Keyword.RETRACE,forge.game.keyword.Keyword.DELVE,forge.game.keyword.Keyword.DREDGE,forge.game.keyword.Keyword.SCAVENGE})
      if(c.hasKeyword(k)) return true;
    for(var sa:c.getAllSpellAbilities()) for(var x=sa; x!=null; x=x.getSubAbility()){ if(x.getParamOrDefault("Origin","").contains("Graveyard")) return true; }
    for(var t:c.getTriggers()) if(t.getParamOrDefault("Destination","").contains("Graveyard") || t.getParamOrDefault("Origin","").contains("Graveyard")) return true;
    for(var st:c.getStaticAbilities()) if(st.getParamOrDefault("AffectedZone","").contains("Graveyard")) return true;
    return false;
  }
  static final Set<String> LAST_SEEN=new HashSet<>();
  /** Take one game from this runner's pool for the arm. The pool file holds {played, granted}; it starts at -DpoolMax
   *  games. With batches on (-DbatchArm/-DbatchRunner), an empty pool claims another batch of -Dbatch games from the
   *  run (scripts/claimbatch.sh). False once there are no games left to play. */
  static boolean claimGame(String file,int max){
    final String arm=System.getProperty("batchArm"), runner=System.getProperty("batchRunner");
    final String cmd=arm!=null&&runner!=null ? "scripts/claimbatch.sh "+arm+" "+runner : null; final int batch=Integer.getInteger("batch",0);
    // early stop: scripts/shard.sh drops a STOP file next to the pool once the run's answer is settled; start no new games
    if(new java.io.File(new java.io.File(file).getAbsoluteFile().getParentFile(),"STOP").exists()) return false;
    try(java.io.RandomAccessFile f=new java.io.RandomAccessFile(file,"rw"); java.nio.channels.FileLock lk=f.getChannel().lock()){
      int used=f.length()>=8?f.readInt():0; int granted=f.length()>=8?f.readInt():max;   // first-round games (or the whole fixed pool)
      if(used>=granted){
        if(cmd==null || batch<=0) return false;
        Process p=new ProcessBuilder("bash","-c",cmd).redirectErrorStream(true).start();
        String outp=new String(p.getInputStream().readAllBytes()).trim(); p.waitFor();
        if(!outp.endsWith("1")) return false;
        granted+=batch;
      }
      f.seek(0); f.writeInt(used+1); f.writeInt(granted); return true;
    }catch(Exception e){ return true; }   // if the pool file fails, fall back to the process's own game count
  }
  /* Dec 28, 2026 fix: a slot map given on the command line (paired swap/package tests: the changed list played as the base
     list with its cut cards' slots taken by the new ones) is kept for every game. The blanking study below used to clear
     the property before each game, so paired runs before this fix played the base list on both sides. */
  static final String SLOT_BLANK0=System.getProperty("sisko.slotBlank");
  static int CardLists_count(Player p){ int n=0; for(var c:p.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(c.getType().hasCreatureType("Officer")) n++; return n; }
  /* adaptive Rank: scripts/shard.sh keeps a plan file of "weight<TAB>card" lines up to date from the run's early reads;
     each game draws from it which card (if any) to force into the opening hand. "@natural" = a normal shuffled game. */
  static String planPick(String file,long seed,int g){
    try{ List<String> L=java.nio.file.Files.readAllLines(java.nio.file.Paths.get(file)); double tot=0; List<double[]> w=new ArrayList<>(); List<String> c=new ArrayList<>();
      for(String l:L){ String[] p=l.split("\t",2); if(p.length<2) continue; double x=Double.parseDouble(p[0]); if(x<=0) continue; tot+=x; w.add(new double[]{tot}); c.add(p[1].trim()); }
      if(tot<=0) return null; double r=new Random(seed*1000003L+g).nextDouble()*tot;
      for(int i=0;i<c.size();i++) if(r<w.get(i)[0]) return c.get(i).equals("@natural")?null:c.get(i);
    }catch(Exception e){ }
    return null; }
  /* tail Rank: once this process has played its share of the first block of normal games (-DtailN0), hold until the run's
     first early read publishes a targeting plan (any card besides "@natural"), so the targeted games aren't spent before
     the plan exists. Waits at most -DtailWait seconds (default 900), once per process; a STOP file ends the wait. */
  static boolean planWaited=false;
  static void waitForPlan(String pf,String poolFile){
    if(planWaited) return; planWaited=true;
    long end=System.currentTimeMillis()+1000L*Integer.getInteger("tailWait",900); boolean said=false;
    java.io.File stop=poolFile==null?null:new java.io.File(new java.io.File(poolFile).getAbsoluteFile().getParentFile(),"STOP");
    while(System.currentTimeMillis()<end){
      try{ for(String l:java.nio.file.Files.readAllLines(java.nio.file.Paths.get(pf))){ String[] q=l.split("\t",2);
          if(q.length==2 && !q[1].trim().equals("@natural") && Double.parseDouble(q[0])>0){ System.out.println("PLAN ready"); return; } } }catch(Exception e){ }
      if(stop!=null && stop.exists()) return;
      if(!said){ System.out.println("PLAN waiting"); said=true; }
      try{ Thread.sleep(5000); }catch(InterruptedException e){ return; } }
    System.out.println("PLAN wait timed out"); }
  /* tail Rank: put card c among p's first 10 cards: a random slot among the kept hand (k cards) and the next 3 draws. A slot in
     the hand swaps it with a random hand card, which goes back into the library below the next 3 draws. */
  static void placeEarly(forge.game.Game game, Player p, String c, Random r){
    forge.game.card.Card card=null; var lib=p.getCardsIn(forge.game.zone.ZoneType.Library);
    for(var x:p.getCardsIn(forge.game.zone.ZoneType.Hand)) if(x.getName().equals(c)) return;   // already in the kept hand
    int i=0; for(var x:lib){ if(i++>=3) break; if(x.getName().equals(c)) return; }               // already among the next 3 draws
    for(var x:lib) if(x.getName().equals(c)) { card=x; break; }
    if(card==null) return;
    var hand=new ArrayList<>(p.getCardsIn(forge.game.zone.ZoneType.Hand)); int k=hand.size(); int slot=r.nextInt(k+3);
    if(slot<k){ var out=hand.get(slot); game.getAction().moveToHand(card,null);
      int n=p.getCardsIn(forge.game.zone.ZoneType.Library).size(); game.getAction().moveToLibrary(out, Math.min(n, 3+r.nextInt(Math.max(1,n-3))), null); }
    else game.getAction().moveToLibrary(card, Math.min(slot-k, p.getCardsIn(forge.game.zone.ZoneType.Library).size()-1), null); }
  // concession thresholds (runaway boards): creatures at least CONCEDE_MIN, total power at least CONCEDE_POWER x the
  // opponents' combined life, creatures at least CONCEDE_RATIO x theirs + 10
  static final int CONCEDE_MIN=Integer.getInteger("sisko.concedeMin",40);
  static final double CONCEDE_POWER=Double.parseDouble(System.getProperty("sisko.concedePower","3"));
  static final double CONCEDE_RATIO=Double.parseDouble(System.getProperty("sisko.concedeRatio","4"));
  static final boolean CONCEDE_WIPE_CHECK=!"false".equals(System.getProperty("sisko.concedeWipeCheck"));
  /** A board wipe an opponent of p holds in hand and can pay for with the mana sources they control, or null. */
  static String wipeHeld(forge.game.Game game, Player p){
    for(Player o:game.getPlayers()){ if(o==p || o.hasLost()) continue;
      int mana=0; for(forge.game.card.Card c:o.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(!c.getManaAbilities().isEmpty()) mana++;
      for(forge.game.card.Card c:o.getCardsIn(forge.game.zone.ZoneType.Hand)){
        if(c.getCMC()>mana) continue;
        for(forge.game.spellability.SpellAbility sa:c.getSpellAbilities()){
          for(forge.game.spellability.SpellAbility s2=sa; s2!=null; s2=s2.getSubAbility()){
            forge.game.ability.ApiType api=s2.getApi(); if(api==null) continue;
            boolean wipe = api==forge.game.ability.ApiType.DestroyAll || api==forge.game.ability.ApiType.DamageAll
              || api==forge.game.ability.ApiType.SacrificeAll
              || (api==forge.game.ability.ApiType.ChangeZoneAll && "Battlefield".equals(s2.getParam("Origin")))
              || (api==forge.game.ability.ApiType.PumpAll && String.valueOf(s2.getParam("NumDef")).startsWith("-"));
            if(wipe) return o.getName()+" holds "+c.getName();
          } } } }
    return null;
  }
  static String slowLine(forge.game.Game game, long t){
    StringBuilder b=new StringBuilder("SLOW t="+t+" turn="+game.getPhaseHandler().getTurn()+" phase="+game.getPhaseHandler().getPhase()+" active="+game.getPhaseHandler().getPlayerTurn().getName()+" stack="+game.getStack().size()+" |");
    try{ for(Player p:game.getRegisteredPlayers()){ int cr=0,tok=0,pow=0,perm=0; for(forge.game.card.Card c:p.getCardsIn(forge.game.zone.ZoneType.Battlefield)){ perm++; if(c.isCreature()){ cr++; pow+=Math.max(0,c.getNetPower()); if(c.isToken()) tok++; } }
      b.append(" ").append(p.getName()).append(p.hasLost()?"(out)":"").append(": life ").append(p.getLife()).append(", ").append(cr).append(" creatures (").append(tok).append(" tokens), power ").append(pow).append(", ").append(perm).append(" permanents;"); } }catch(Throwable x){ b.append(" ?"); }
    return b.toString();
  }
  // mana a spell adds this turn minus its cost (Sol Ring +1, Dark Ritual +2; Signets, dorks without haste and tapped rocks 0):
  // the same rule as forge.ai.ManaFirst, here so the turn log measures it on any engine (Dec 14, 2026)
  static int produced(forge.game.spellability.SpellAbility m){
    if(m.hasParam("Amount")) try{ return Integer.parseInt(m.getParam("Amount").trim()); }catch(NumberFormatException e){ return 1; }
    String p=m.getParamOrDefault("Produced",""); if(p.isEmpty()) return 0; if(p.startsWith("Combo")||p.startsWith("Any")) return 1; return p.trim().split("\\s+").length; }
  static int netMana(forge.game.spellability.SpellAbility sa){
    var c=sa.getHostCard(); if(c==null) return 0; int cost=c.getCMC();
    if(c.isInstant()||c.isSorcery()){ int add=0; for(var s=sa; s!=null; s=s.getSubAbility()) if(s.getApi()==forge.game.ability.ApiType.Mana) add+=produced(s); return add-cost; }
    if(!c.isPermanent()||c.isLand()||c.isCreature()&&!c.hasKeyword(forge.game.keyword.Keyword.HASTE)) return 0;
    String txt=c.getOracleText()==null?"":c.getOracleText().toLowerCase(); if(txt.contains("enters tapped")||txt.contains("enters the battlefield tapped")) return 0;
    int best=0; for(var m:c.getManaAbilities()){ if(m.getPayCosts()!=null && m.getPayCosts().getTotalMana()!=null && m.getPayCosts().getTotalMana().getCMC()>0) continue; best=Math.max(best,produced(m)); }
    return best-cost; }
  /** Jan 2, 2027 (user: "Fix the flood"): a game once wrote 65 GB to stderr. Each distinct line is kept at most 200 times,
   *  and stderr stops after 200 MB per process (one notice each), so a looping warning can't fill a runner's disk.
   *  -Dsisko.errCapMB=0 turns the cap off. */
  static void capStderr(){
    final long capMB=Long.getLong("sisko.errCapMB",200L); if(capMB<=0) return;
    final java.io.PrintStream raw=System.err; final long cap=capMB<<20;
    final java.util.Map<String,Integer> seen=new java.util.HashMap<>();
    System.setErr(new java.io.PrintStream(new java.io.OutputStream(){
      final java.io.ByteArrayOutputStream line=new java.io.ByteArrayOutputStream(); long bytes=0; boolean full=false;
      @Override public synchronized void write(int b){
        if(b=='\n'){ flushLine(); } else if(line.size()<8000) line.write(b); }
      @Override public synchronized void write(byte[] buf,int off,int len){ for(int i=0;i<len;i++) write(buf[off+i]); }
      void flushLine(){
        String l=line.toString(java.nio.charset.StandardCharsets.UTF_8); line.reset(); if(full) return;
        String key=l.length()>300?l.substring(0,300):l;
        int c=seen.size()<200000?seen.merge(key,1,Integer::sum):201;
        if(c>200){ if(c==201) { raw.println("[stderr: further copies of this line dropped] "+key); bytes+=key.length()+40; } return; }
        raw.println(l); bytes+=l.length()+1;
        if(bytes>cap){ full=true; raw.println("[stderr: "+capMB+" MB cap reached, rest dropped]"); raw.flush(); }
      }
      @Override public synchronized void flush(){ raw.flush(); }
    }, true));
  }

  public static void main(String[] a) throws Exception {
    capStderr();
    String res=a[0]; int n=Integer.parseInt(a[1]); long seed=Long.parseLong(a[2]); int timeout=Integer.parseInt(a[3]); boolean log=a[4].equals("log");
    List<String> decks=Arrays.asList(a).subList(5,a.length);
    Lang.createInstance("en-US");
    try { Localizer.getInstance().initialize("en-US", res+"/languages"); } catch(Throwable t){ System.err.println("loc "+t); }
    { var contents = FileSection.parseSections(FileUtil.readFile(res+"/lists/TypeLists.txt"));
      for (String s: contents.keySet()) forge.card.CardType.Helper.parseTypes(s, contents.get(s));
      forge.card.CardType.Constant.LOADED.set();
      for (String s: FileUtil.readFile(res+"/lists/NonStackingKWList.txt")) if (s.length()>1) forge.game.card.CardUtil.NON_STACKING_LIST.add(s); }
    long t0=System.currentTimeMillis();
    new StaticData(new CardStorageReader(res+"/cardsfolder",null,false), new CardStorageReader(res+"/tokenscripts",null,false), null,null,
       res+"/editions", java.nio.file.Files.createTempDirectory("ce").toString(), res+"/blockdata", res+"/setlookup", "Latest Art All Editions", true,false,false,false,null);
    AiProfileUtil.loadAllProfiles(res+"/ai");
    // card picture folders (Dec 15, 2026): never used headless, but copying a game for a lookahead rollout looks a card's
    // picture up (CardDb.getCardFromSet -> PaperCard.hasImage); unset, that threw and the rollout fell back to the rules
    { String t=java.nio.file.Files.createTempDirectory("pics").toString(); ImageKeys.initializeDirs(t, new HashMap<>(), t, t, t, t, t, t, t); }
    final String LD=res+"/lists/";
    forge.ai.simulation.AiCardLists.configure(() -> FileUtil.readFile(LD+"ai-card-roles.txt"), () -> FileUtil.readFile(LD+"commander-bracket-combos.txt"), () -> FileUtil.readFile(LD+"ai-commander-combos.txt"));
    forge.ai.simulation.ComboCatalog.configure(() -> FileUtil.readFile(LD+"ai-combos.txt"));
    System.err.println("db loaded "+(System.currentTimeMillis()-t0)+"ms");
    MyRandom.setRandom(new Random(seed));
    GameRules rules=new GameRules(GameType.Commander); rules.setAppliedVariants(EnumSet.of(GameType.Commander)); rules.setSimTimeout(timeout);
    List<Deck> ds=new ArrayList<>(); for(String d:decks){ Deck dk=DeckSerializer.fromFile(new File(d)); if(dk==null) throw new RuntimeException("bad deck "+d); ds.add(dk);
      for(var e:dk.getMain()) { } }
    Map<String,Integer> wins=new LinkedHashMap<>(); for(Deck d:ds) wins.put(d.getName(),0); wins.put("Draw",0);
    final Runnable[] dmgHook={null};
    // shared quota: the processes on one runner that play the same arm draw games from one pool (a counter file),
    // so a process that gets slow games doesn't hold the runner up while its neighbours sit idle
    final String poolFile=System.getProperty("pool"); final int poolMax=Integer.getInteger("poolMax",0);
    // -Dsisko.blankReached=F (Dec 16, 2026, design "blanking" with "reached"): every game is played twice from the same seed,
    // first with the full deck ("PASS\t0"), then with a share F of the spells that game reached blanked in their own slots
    // ("PASS\t1"). Rules-only games replay move for move until the first blank is drawn, so every blank counts.
    final double blankReached=Double.parseDouble(System.getProperty("sisko.blankReached","0")); final int PASSES=blankReached>0?2:1;
    int g0=Integer.getInteger("start",0); for(int vg=g0*PASSES; vg<(g0+n)*PASSES; vg++){ final int g=vg/PASSES, pass=vg%PASSES; if(pass==0 && poolFile!=null && !claimGame(poolFile,poolMax)) break; dmgHook[0]=null;
      if(PASSES==2){ System.out.println("PASS\t"+pass); }
      // rotate seating so the first-player advantage is spread out
      Random gr=new Random(seed*100003L+g); MyRandom.setRandom(new Random(seed*7919L+g));
      int fixedN=Integer.getInteger("fixed",1); List<Deck> pod=new ArrayList<>(ds.subList(0,fixedN)); List<Deck> pool=new ArrayList<>(ds.subList(fixedN,ds.size())); Collections.shuffle(pool,gr); pod.addAll(pool.subList(0,Math.min(4-fixedN,pool.size())));
      // reached-mode blanking: the replay copies the full-deck game's keep/mulligan choices (engine class forge.ai.MullReplay, where present)
      if(PASSES==2 && fixedN>=1) try{ Class.forName("forge.ai.MullReplay").getMethod("start",String.class,String.class).invoke(null, pass==0?"record":"replay", ds.get(0).getName()); }catch(Throwable mrx){}
      final Set<String> trackedNames=new HashSet<>(); for(Deck d:ds.subList(0,fixedN)) trackedNames.add(d.getName());
      // -Dsisko.newRulesTracked=true: the Dec 16, 2026 rule changes (forge.ai.RuleScope) apply to the tracked deck only
      if(Boolean.getBoolean("sisko.newRulesTracked")) System.setProperty("sisko.newRulesOnly", trackedNames.isEmpty() ? "-none-" : String.join("|", trackedNames));
      List<RegisteredPlayer> pp=new ArrayList<>(); int k=pod.size();
      for(int j=0;j<k;j++){ Deck d=pod.get((j+g)%k); RegisteredPlayer rp=RegisteredPlayer.forCommander(d); LobbyPlayerAi lp=new LobbyPlayerAi(d.getName(),null); lp.setAiProfile(trackedNames.contains(d.getName()) ? System.getProperty("sisko.profile","Default") : System.getProperty("sisko.oppProfile","Default")); /* tested deck's AI settings; opponents' AI settings */ rp.setPlayer(lp); pp.add(rp);}
      /* blanking study (EXPERIMENTS.md, design "blanking"): -Dsisko.blankFrac=F blanks a random share F of the tested
         deck's distinct spells for this game, each in its own card's library slot (engine: -Dsisko.slotBlank, Match),
         numbered Test Blank 01.. so a blank seen tells whose slot it took. Its own random stream: the game's are untouched.
         "BLANKED\t<card>=Test Blank NN\t..." line before the G line. */
      { final double bf=PASSES==2 ? (pass==1 ? blankReached : 0) : Double.parseDouble(System.getProperty("sisko.blankFrac","0")); if(SLOT_BLANK0==null) System.clearProperty("sisko.slotBlank"); else System.setProperty("sisko.slotBlank",SLOT_BLANK0);
        if(bf>0 && fixedN>=1){ Deck td=ds.get(0); List<String> spells=new ArrayList<>();
          for(var en:td.getMain()){ var pc=en.getKey(); if(!pc.getRules().getType().isLand() && !spells.contains(pc.getName()) && (PASSES==1 || LAST_SEEN.contains(pc.getName()))) spells.add(pc.getName()); }
          Collections.sort(spells); Collections.shuffle(spells,new Random(seed*31337L+g));
          int nb=PASSES==2 ? Math.max(spells.isEmpty()?0:1,(int)Math.round(bf*spells.size())) : (int)Math.round(bf*spells.size());
          /* -Dsisko.blankCount=N: exactly N blanks per game (additivity check) */ final int bc=Integer.getInteger("sisko.blankCount",0); if(bc>0) nb=Math.min(bc,spells.size());
          List<String> pick=new ArrayList<>(spells.subList(0,Math.min(nb,Math.min(40,spells.size())))); Collections.sort(pick);
          StringBuilder prop=new StringBuilder(td.getName()).append("|"), line=new StringBuilder("BLANKED");
          for(int b=0;b<pick.size();b++){ String bn=String.format("Test Blank %02d",b+1); prop.append(b>0?";":"").append(pick.get(b)).append("=").append(bn); line.append("\t").append(pick.get(b)).append("=").append(bn); }
          System.setProperty("sisko.slotBlank",prop.toString()); System.out.println(line); } }
      Match mc=new Match(rules,pp,"T"); Game game=mc.createGame(); game.setNoGUIUser();
      { /* Forge's lookahead search (flat Monte Carlo): only the desktop app switches it on, so headless games need it here.
           -Dsisko.mc / -Dsisko.oppMc: off | on (profile budgets) | max (desktop budgets) for the tested deck / its opponents */
        String mt=System.getProperty("sisko.mc","off"), mo=System.getProperty("sisko.oppMc","off");
        game.AI_FLAT_MONTE_CARLO_MAX = mt.equals("max") || mo.equals("max");
        for(Player pl:game.getPlayers()) if(pl.getController() instanceof PlayerControllerAi){
          String m=trackedNames.contains(pl.getName()) ? mt : mo;
          ((PlayerControllerAi)pl.getController()).getAi().setFlatMonteCarloOverride(!m.equals("off")); } }
      // -Dsisko.fullSim=tracked|all (Dec 20, 2026): Forge's sequence planner (SpellAbilityPicker: tries real sequences of
      // plays on copies of the game, up to 3 deep, keeps the best plan) chooses the plays instead of the rules AI
      { String fs=System.getProperty("sisko.fullSim","off");
        if(!fs.equals("off")) for(Player pl:game.getPlayers()) if(pl.getController() instanceof PlayerControllerAi && (fs.equals("all") || trackedNames.contains(pl.getName())))
          ((PlayerControllerAi)pl.getController()).getAi().setUseSimulation(forge.ai.AIOption.USE_FULL_SIMULATION); }
      // testing: -Dsisko.smartCombat=tracked switches the SmartCombat attack planner on for the tracked deck only (=all: the AI turns it on for everyone)
      if("tracked".equals(System.getProperty("sisko.smartCombat"))) for(Player pl:game.getPlayers()) if(pl.getController() instanceof PlayerControllerAi && trackedNames.contains(pl.getName())){
        try{ Object ai=((PlayerControllerAi)pl.getController()).getAi(); ai.getClass().getField("smartCombat").setBoolean(ai,true); }catch(Throwable x){} }
      if("tracked".equals(System.getProperty("sisko.smartBlock"))) for(Player pl:game.getPlayers()) if(pl.getController() instanceof PlayerControllerAi && trackedNames.contains(pl.getName())){
        try{ Object ai=((PlayerControllerAi)pl.getController()).getAi(); ai.getClass().getField("smartBlock").setBoolean(ai,true); }catch(Throwable x){} }
      /* -DroundCap=N: end the game as a draw once round N is over (a round = every player's turn). Unlike the
         real-time limit, every deck and AI setting gets the same amount of game, whatever its speed. */
      final boolean[] cut={false}; final Throwable[] crashed={null};
      { final int cap=Integer.getInteger("roundCap",0), np=game.getRegisteredPlayers().size();
        if(cap>0) game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void rcap(forge.game.event.GameEventTurnBegan e){
          if(!cut[0] && game.getPhaseHandler().getTurn() > cap*np){ cut[0]=true; try{ game.setGameOver(forge.game.GameEndReason.Draw);}catch(Throwable x){} } } }); }
      // concession: a player whose board has run away with the game (dozens of creatures, total power several times
      // what the opponents have left in life, and far more creatures than all of them together) wins, the way a real
      // table concedes. Token engines otherwise grow boards of hundreds or thousands of creatures that the AI takes
      // minutes per turn to handle, and the game hits the time limit undecided. -Dsisko.concede=false turns it off.
      final boolean[] conceded={false};
      // checked between phases, after every spell or ability resolves, and every 10 tokens created: token engines
      // (Scute Swarm doubling) can grow a board by thousands within one phase
      final int[] tokens={0}; final boolean[] heldNoted={false};
      final Runnable runaway=()->{
        if(game.isGameOver() || conceded[0]) return;
        for(Player rp:game.getPlayers()){ if(rp.hasLost()) continue; int rcr=0; long rpow=0;
          for(forge.game.card.Card rc:rp.getCreaturesInPlay()){ rcr++; rpow+=Math.max(0,rc.getNetPower()); }
          if(rcr<CONCEDE_MIN) continue;
          long rlife=0; int rocr=0; boolean rany=false;
          for(Player ro:game.getPlayers()){ if(ro==rp || ro.hasLost()) continue; rany=true; rlife+=Math.max(1,ro.getLife()); rocr+=ro.getCreaturesInPlay().size(); }
          if(rany && rpow>=CONCEDE_POWER*rlife && rcr>=CONCEDE_RATIO*rocr+10){
            // no concession while an opponent holds a board wipe they can pay for: the game isn't decided yet
            String wipe=CONCEDE_WIPE_CHECK? wipeHeld(game, rp) : null;
            if(wipe!=null){ if(!heldNoted[0]){ heldNoted[0]=true; System.out.println("CONCEDEHOLD "+rp.getName()+" | "+wipe); } continue; }
            conceded[0]=true; System.out.println("CONCEDE "+rp.getName()+" turn="+game.getPhaseHandler().getTurn()+" creatures="+rcr+" power="+rpow+" oppLife="+rlife+" oppCreatures="+rocr);
            for(Player ro:game.getPlayers()) if(ro!=rp && !ro.hasLost()) ro.concede();
            try{ game.getAction().checkGameOverCondition(); }catch(Throwable rx){} return; } } };
      if(!"false".equals(System.getProperty("sisko.concede"))) game.subscribeToEvents(new Object(){
        @com.google.common.eventbus.Subscribe public void ph(forge.game.event.GameEventTurnPhase e){ runaway.run(); }
        @com.google.common.eventbus.Subscribe public void res(forge.game.event.GameEventSpellResolved e){ runaway.run(); }
        @com.google.common.eventbus.Subscribe public void tok(forge.game.event.GameEventTokenCreated e){ if(++tokens[0]%10==0) runaway.run(); } });
      /* -Dsisko.combatLog=true: diagnostics only (no effect on play). One COMBAT line per player turn: who could attack,
         who was attacked, every opponent's state at the start of combat (life, Forge's threat score, untapped blockers
         and their power, total board power), and what combat did. bench/combat.py summarises the lines. */
      if(Boolean.getBoolean("sisko.combatLog")) game.subscribeToEvents(new Object(){
        Player act; String snap; int able; long ablePow, myPow; Map<Player,Integer> life0=new HashMap<>();
        Set<forge.game.card.Card> atk=new HashSet<>(), blk=new HashSet<>(); Map<String,Integer> tgt=new TreeMap<>(); Map<String,int[]> missed=new TreeMap<>(); long attPow; boolean done;
        String nm(Player p){ return p.getName().replace(' ','_'); }
        void flush(){
          if(act==null || done) return; done=true;
          if(snap==null) take();
          int dmg=0; StringBuilder lethalKill=new StringBuilder();
          for(Map.Entry<Player,Integer> en:life0.entrySet()){ int d=en.getValue()-en.getKey().getLife(); if(d>0) dmg+=d; }
          int ad=0, bd=0; for(forge.game.card.Card c:atk) if(!c.isInPlay()) ad++; for(forge.game.card.Card c:blk) if(!c.isInPlay()) bd++;
          StringBuilder tg=new StringBuilder(); for(Map.Entry<String,Integer> en:tgt.entrySet()) tg.append(tg.length()>0?",":"").append(en.getKey()).append(':').append(en.getValue());
          StringBuilder dead=new StringBuilder(); for(Player o:life0.keySet()) if(o.hasLost()) dead.append(dead.length()>0?",":"").append(nm(o));
          System.out.println("COMBAT t="+game.getPhaseHandler().getTurn()+" p="+nm(act)+" able="+able+" ablePow="+ablePow+" att="+atk.size()+" attPow="+attPow
            +" me="+myPow+":"+act.getLife()+" tgt="+(tg.length()>0?tg:"-")+" dmg="+dmg+" attDied="+ad+" blocks="+blk.size()+" blkDied="+bd+" dead="+(dead.length()>0?dead:"-")+" missed="+(missed.isEmpty()?"-":missed.entrySet().stream().map(en->en.getKey()+":"+en.getValue()[0]+":"+en.getValue()[1]).collect(java.util.stream.Collectors.joining(",")))+" opps="+snap); }
        void take(){   // the board at the start of combat
          myPow=0; for(forge.game.card.Card c:act.getCreaturesInPlay()) myPow+=Math.max(0,c.getNetPower());
          able=0; ablePow=0; for(forge.game.card.Card c:act.getCreaturesInPlay()){ boolean ok; try{ ok=forge.game.combat.CombatUtil.canAttack(c); }catch(Throwable x){ ok=!c.isTapped() && !c.isSick(); }
            if(ok){ able++; ablePow+=Math.max(0,c.getNetCombatDamage()); } }
          StringBuilder sb=new StringBuilder(); life0.clear();
          for(Player o:game.getPlayers()){ if(o==act || o.hasLost()) continue; life0.put(o,o.getLife());
            int bl=0; long blPow=0, bp=0; for(forge.game.card.Card c:o.getCreaturesInPlay()){ bp+=Math.max(0,c.getNetPower()); boolean cb; try{ cb=forge.game.combat.CombatUtil.canBlock(c); }catch(Throwable x){ cb=!c.isTapped(); } if(cb){ bl++; blPow+=Math.max(0,c.getNetPower()); } }
            int th; try{ th=forge.ai.ComputerUtil.evaluateBoardPosition(act,o); }catch(Throwable x){ th=-1; }
            sb.append(sb.length()>0?",":"").append(nm(o)).append(':').append(o.getLife()).append(':').append(th).append(':').append(bl).append(':').append(blPow).append(':').append(bp).append(':').append(o.getCreaturesInPlay().size()); }
          snap=sb.length()>0?sb.toString():"-"; }
        @com.google.common.eventbus.Subscribe public void tb(forge.game.event.GameEventTurnBegan e){ flush();
          act=game.getPhaseHandler().getPlayerTurn(); snap=null; done=false; atk.clear(); blk.clear(); tgt.clear(); missed.clear(); attPow=0; life0.clear(); }
        @com.google.common.eventbus.Subscribe public void ph(forge.game.event.GameEventTurnPhase e){ if(act==null || done) return;
          forge.game.phase.PhaseType t=game.getPhaseHandler().getPhase();
          if(snap==null && (t==forge.game.phase.PhaseType.COMBAT_BEGIN || t==forge.game.phase.PhaseType.COMBAT_DECLARE_ATTACKERS || t==forge.game.phase.PhaseType.MAIN2)) take();
          if(t==forge.game.phase.PhaseType.END_OF_TURN) flush(); }
        @com.google.common.eventbus.Subscribe public void ad(forge.game.event.GameEventAttackersDeclared e){
          forge.game.combat.Combat cb=game.getCombat(); if(cb==null || act==null) return; if(snap==null) take();
          for(forge.game.card.Card c:cb.getAttackers()){ if(!atk.add(c)) continue; attPow+=Math.max(0,c.getNetCombatDamage()); Player d=cb.getDefenderPlayerByAttacker(c); tgt.merge(d==null?"?":nm(d),1,Integer::sum); } }
        @com.google.common.eventbus.Subscribe public void bd(forge.game.event.GameEventBlockersDeclared e){
          forge.game.combat.Combat cb=game.getCombat(); if(cb==null) return; blk.addAll(cb.getAllBlockers());
          // missed blocks (Dec 17, 2026): an attacker left unblocked although its defender had an untapped creature that
          // could legally block it; per defender, how many and their damage
          for(forge.game.card.Card a:cb.getAttackers()){ if(cb.isBlocked(a)) continue; Player d=cb.getDefenderPlayerByAttacker(a); if(d==null) continue;
            boolean could=false; for(forge.game.card.Card b:d.getCreaturesInPlay()){ try{ if(!b.isTapped() && !cb.isBlocking(b) && forge.game.combat.CombatUtil.canBlock(a,b)){ could=true; break; } }catch(Throwable x){} }
            if(could){ int[] m=missed.computeIfAbsent(nm(d),k->new int[2]); m[0]++; m[1]+=Math.max(0,a.getNetCombatDamage()); } } }
        @com.google.common.eventbus.Subscribe public void go(forge.game.event.GameEventGameOutcome e){ flush(); } });
      // end the game as soon as every tracked (fixed) deck is out: its result is already a loss, so nothing measured changes
      final boolean[] trackedOut={false};
      if(!Boolean.getBoolean("full")) { final Set<String> mine=new HashSet<>(); for(Deck d:ds.subList(0,fixedN)) mine.add(d.getName());   /* -Dfull=true: play every game to the end (power ladder needs every winner) */
        game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void endIfOut(forge.game.event.GameEventTurnBegan e){
          if(game.isGameOver()) return; boolean any=false, alive=false;
          for(Player x:game.getRegisteredPlayers()) if(mine.contains(x.getName())){ any=true; if(!x.hasLost()) alive=true; }
          if(any && !alive){ trackedOut[0]=true; game.setGameOver(forge.game.GameEndReason.Draw); } } }); }
      final String auditDeck=System.getProperty("audit"); // deck audit: log the kept opening hand + next 3 draws ("TOP" line, before the G line)
      final String[] earlyCard={null}; final Random[] earlyRng={null};   // tail Rank: the card to deal early this game (set below)
      if(auditDeck!=null){ final boolean[] said={false};
        game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void tbA(forge.game.event.GameEventTurnBegan e){
          if(said[0]) return; said[0]=true;
          for(Player p:game.getRegisteredPlayers()) if(p.getName().equals(auditDeck)){
            if(earlyCard[0]!=null) placeEarly(game,p,earlyCard[0],earlyRng[0]);
            List<String> top=new ArrayList<>();
            for(var c:p.getCardsIn(forge.game.zone.ZoneType.Hand)) top.add(c.getName());
            int i=0; for(var c:p.getCardsIn(forge.game.zone.ZoneType.Library)){ if(i++>=3) break; top.add(c.getName()); }
            System.out.println("TOP "+String.join("|",top)); } } }); }
      // card-usage log (with -Dusage): for each spell the audited deck held, how long it sat in hand while affordable and whether it was cast
      final Map<String,int[]> use=new LinkedHashMap<>(); final int[] ut={0}; // name -> [firstSeenTurn, affordableTurnsHeld, cast, castTurn, turnsInHand]
      /* -Dsisko.deathLog=true (Dec 17, 2026): how the audited deck dies. Every hit it takes (source card, controller,
         amount, combat or not, infect) and every other life loss, with the turn; at game end, if it lost, one DEATH line:
         the turn, its life at the start of the last full round, and the round's damage grouped by source and kind. */
      final List<String[]> hits=new ArrayList<>(); final int[] lifeAtRound={40,0};
      if(auditDeck!=null && Boolean.getBoolean("sisko.deathLog")) game.subscribeToEvents(new Object(){
        @com.google.common.eventbus.Subscribe public void dmg(forge.game.event.GameEventPlayerDamaged e){
          if(e.target()!=null && auditDeck.equals(e.target().getName())){ String src=e.source()==null?"?":e.source().getName();
            String ctl=e.source()==null||e.source().getController()==null?"?":e.source().getController().getName();
            hits.add(new String[]{""+game.getPhaseHandler().getTurn(), src, ctl, ""+e.amount(), e.infect()?"infect":e.combat()?"combat":"noncombat"}); } }
        @com.google.common.eventbus.Subscribe public void tb(forge.game.event.GameEventTurnBegan e){
          for(Player p:game.getRegisteredPlayers()) if(p.getName().equals(auditDeck) && e.turnOwner()!=null && e.turnOwner().getName().equals(auditDeck)){ lifeAtRound[0]=p.getLife(); lifeAtRound[1]=game.getPhaseHandler().getTurn(); } } });
      if(auditDeck!=null && System.getProperty("usage")!=null) game.subscribeToEvents(new Object(){
        @com.google.common.eventbus.Subscribe public void uTurn(forge.game.event.GameEventTurnBegan e){
          for(Player p:game.getRegisteredPlayers()) if(p.getName().equals(auditDeck) && e.turnOwner().toString().contains(p.getName())){ ut[0]++;
            int mana=p.getLandsInPlay().size();
            for(var c:p.getCardsIn(forge.game.zone.ZoneType.Hand)){ if(c.isLand()) continue;
              int[] r=use.computeIfAbsent(c.getName(),k->new int[]{ut[0],0,0,0,0}); if(r[2]==0){ r[4]++; if(c.getCMC()<=mana) r[1]++; } } } }
        @com.google.common.eventbus.Subscribe public void uZone(forge.game.event.GameEventCardChangeZone e){
          if(e.from()!=null && e.to()!=null && e.from().zoneType()==forge.game.zone.ZoneType.Hand && e.to().zoneType()==forge.game.zone.ZoneType.Stack
             && e.card().getController()!=null && e.card().getController().getName().equals(auditDeck)){
            int[] r=use.computeIfAbsent(e.card().getName(),k->new int[]{ut[0],0,0,0,0}); if(r[2]==0){ r[2]=1; r[3]=ut[0]; } } } });
      // Rank (-Daudit): every card of the audited deck it encountered, with the audited player's
      // own turn when it first did. Encountered = in the kept opening hand, put into hand later (drawn, tutored, returned),
      // put onto the battlefield from anywhere, or cast from anywhere (e.g. from exile). Milled or exiled-and-never-played
      // cards don't count, nor do tokens, the commander, or cards seen only in mulligan hands. "SEEN" line before the G line.
      final Map<String,Integer> seenA=new LinkedHashMap<>(); final int[] seenT={0}; final boolean[] seenGo={false}; final List<String> keptHand=new ArrayList<>();   // the kept opening hand (after mulligans): "HAND" line
      // Dec 28, 2026 (user): the audited deck's library order at the same moment (top first): "LIB" line. With HAND it
      // gives every card's starting depth, which the shuffle randomizes: rankings can compare games by where a card
      // started (opening hand, top 10, 10-20 ... deep = not reached), a causal estimate next to "when seen". Logging only.
      final List<String> libOrder=new ArrayList<>();
      // Dec 30, 2026 (user): the audited deck's library order as the game begins, before the opening hand is dealt (top first;
      // the first 7 are the first hand dealt, before any mulligan): "DEAL" line. Unlike HAND (the kept hand) it is a pure coin
      // flip, so the reach-curve In Deck can use it without keep/mulligan bias. Logging only.
      final List<String> dealOrder=new ArrayList<>();
      if(auditDeck!=null) game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void deal(forge.game.event.GameEventGameStarted e){
        if(!dealOrder.isEmpty()) return;
        for(Player p:game.getRegisteredPlayers()) if(p.getName().equals(auditDeck))
          for(var c:p.getCardsIn(forge.game.zone.ZoneType.Library)) dealOrder.add(c!=null && !c.isToken() && !c.isCommander() && c.getName()!=null && !c.getName().isEmpty() ? c.getName() : "-"); } });
      // -Dsisko.stateLog (Dec 18, 2026): every seat's state at the end of every turn, for fitting what life, cards, lands and
      // board are worth in win chance. STATE turn active | seat life hand lands creatures power otherNonland lost untappedManaSources castable evasivePower engines(repeating triggers only) commanderCasts maxCommanderDamageTaken
        // triggers by kind: enters, cast, phase, leaves-battlefield, attack, other ... ;
      // WINNER at the end of the game.
    final java.util.Map<String,Integer> drawn=new java.util.HashMap<>(), discarded=new java.util.HashMap<>();
    if(Boolean.getBoolean("sisko.stateLog")) game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void zc(forge.game.event.GameEventCardChangeZone e){
      if(e.from()==null || e.to()==null || e.from().player()==null) return; String who=e.from().player().getName();
      if(e.from().zoneType()==forge.game.zone.ZoneType.Library && e.to().zoneType()==forge.game.zone.ZoneType.Hand) drawn.merge(who,1,Integer::sum);
      else if(e.from().zoneType()==forge.game.zone.ZoneType.Hand && e.to().zoneType()==forge.game.zone.ZoneType.Graveyard) discarded.merge(who,1,Integer::sum); } });
    // stateLog v5 (Dec 21): HOLD = at the end of each turn, every seat's instant-speed options (instants and flash in hand,
    // non-mana abilities that aren't sorcery-speed) as type:manaValue, with its untapped mana sources; USE = every
    // instant-speed spell or ability used, by whom, on whose turn, its type and mana value
    if(Boolean.getBoolean("sisko.stateLog")) game.subscribeToEvents(new Object(){
      @com.google.common.eventbus.Subscribe public void hPhase(forge.game.event.GameEventTurnPhase e){
        if(e.phase()!=forge.game.phase.PhaseType.END_OF_TURN) return;
        var ph=game.getPhaseHandler(); StringBuilder b=new StringBuilder("HOLD\t"+ph.getTurn()+"\t"+ph.getPlayerTurn().getName());
        for(Player p:game.getRegisteredPlayers()){ if(p.hasLost()) continue; int unt=0;
          for(var c:p.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(c.isUntapped() && !c.getManaAbilities().isEmpty()) unt++;
          b.append("\t").append(p.getName()).append(' ').append(unt);
          for(var c:p.getCardsIn(forge.game.zone.ZoneType.Hand)){ if(c.isLand() || !(c.isInstant() || c.hasKeyword(forge.game.keyword.Keyword.FLASH))) continue;
            forge.game.spellability.SpellAbility sp=null; for(var x:c.getSpellAbilities()) if(x.isSpell()){ sp=x; break; }
            if(sp!=null) b.append(' ').append(holdType(sp,c)).append(':').append(c.getCMC()); }
          for(var c:p.getCardsIn(forge.game.zone.ZoneType.Battlefield)) for(var x:c.getSpellAbilities()){
            if(!x.isActivatedAbility() || x.isManaAbility() || x.getRestrictions()==null || x.getRestrictions().isSorcerySpeed()) continue;
            int mv=x.getPayCosts()==null || x.getPayCosts().getTotalMana()==null ? 0 : x.getPayCosts().getTotalMana().getCMC();
            b.append(" ability-").append(holdType(x,null)).append(':').append(mv); } }
        System.out.println(b); }
      // TGT (Dec 21): a removal-type spell or ability aimed at another player's permanent, with what that player could
      // answer it with right now (affordable protection and counters in hand, protection abilities); RESP: a player
      // casting or activating something while an opponent's spell or ability that targets their permanent is on the stack
      @com.google.common.eventbus.Subscribe public void hTarget(forge.game.event.GameEventSpellAbilityCast e){
        if(e.sa()==null) return; forge.game.spellability.SpellAbility sa=null;
        for(var si:game.getStack()){ var x=si.getSpellAbility(); if(x!=null && x.getId()==e.sa().getId()){ sa=x; break; } }
        if(sa==null || sa.getActivatingPlayer()==null || sa.getHostCard()==null) return;
        Player caster=sa.getActivatingPlayer(); var ph=game.getPhaseHandler();
        // RESP: is something of another player's on the stack aimed at one of the caster's permanents?
        if(!sa.isManaAbility()) for(var si:game.getStack()){ var x=si.getSpellAbility(); if(x==null || x.getId()==sa.getId() || x.getActivatingPlayer()==null || x.getActivatingPlayer()==caster) continue;
          String hit=null; for(var s2=x; s2!=null && hit==null; s2=s2.getSubAbility()) for(var tc:s2.getTargets().getTargetCards()) if(tc.getController()==caster){ hit=tc.getName(); break; }
          if(hit!=null){ System.out.println("RESP\t"+ph.getTurn()+"\t"+ph.getPlayerTurn().getName()+"\t"+caster.getName()+"\t"+(sa.isSpell()?"":"ability-")+holdType(sa,sa.isSpell()?sa.getHostCard():null)+"\t"+sa.getHostCard().getName()+"\t"+(x.getHostCard()==null?"?":x.getHostCard().getName())+"\t"+hit); break; } }
        // TGT
        String kind=holdType(sa,null); if(!"removal".equals(kind) && !(sa.getApi()==forge.game.ability.ApiType.Pump && sa.getParamOrDefault("NumDef","").startsWith("-"))) return;
        for(var s2=sa; s2!=null; s2=s2.getSubAbility()) for(var tc:s2.getTargets().getTargetCards()){
          Player v=tc.getController(); if(v==null || v==caster || !tc.isInZone(forge.game.zone.ZoneType.Battlefield)) continue;
          int unt=0; for(var c:v.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(c.isUntapped() && !c.getManaAbilities().isEmpty()) unt++;
          int prot=0, ctr=0, aprot=0;
          for(var c:v.getCardsIn(forge.game.zone.ZoneType.Hand)){ if(c.isLand() || !(c.isInstant() || c.hasKeyword(forge.game.keyword.Keyword.FLASH)) || c.getCMC()>unt) continue;
            forge.game.spellability.SpellAbility sp=null; for(var x:c.getSpellAbilities()) if(x.isSpell()){ sp=x; break; }
            String t=sp==null?"":holdType(sp,c); if("protect".equals(t)) prot++; else if("counter".equals(t)) ctr++; }
          for(var c:v.getCardsIn(forge.game.zone.ZoneType.Battlefield)) for(var x:c.getSpellAbilities()){
            if(!x.isActivatedAbility() || x.isManaAbility() || x.getRestrictions()==null || x.getRestrictions().isSorcerySpeed()) continue;
            int mv=x.getPayCosts()==null || x.getPayCosts().getTotalMana()==null ? 0 : x.getPayCosts().getTotalMana().getCMC();
            if(mv<=unt && "protect".equals(holdType(x,null))) aprot++; }
          System.out.println("TGT\t"+ph.getTurn()+"\t"+ph.getPlayerTurn().getName()+"\t"+caster.getName()+"\t"+v.getName()+"\t"+sa.getHostCard().getName()+"\t"+tc.getName()
            +"\t"+tc.getCMC()+"\t"+(tc.isCreature()?tc.getNetPower():-1)+"\t"+(tc.isCommander()?1:0)+"\t"+unt+"\t"+prot+"\t"+ctr+"\t"+aprot); }
      }
      @com.google.common.eventbus.Subscribe public void hUse(forge.game.event.GameEventSpellAbilityCast e){
        if(e.sa()==null) return; forge.game.spellability.SpellAbility sa=null;
        for(var si:game.getStack()){ var x=si.getSpellAbility(); if(x!=null && x.getId()==e.sa().getId()){ sa=x; break; } }
        if(sa==null || sa.getHostCard()==null || sa.getActivatingPlayer()==null || sa.isManaAbility() || sa.isTrigger()) return;
        var c=sa.getHostCard(); boolean spell=sa.isSpell();
        if(spell && !(c.isInstant() || c.hasKeyword(forge.game.keyword.Keyword.FLASH))) return;
        var ph=game.getPhaseHandler(); Player who=sa.getActivatingPlayer();
        int mv=spell ? c.getCMC() : (sa.getPayCosts()==null || sa.getPayCosts().getTotalMana()==null ? 0 : sa.getPayCosts().getTotalMana().getCMC());
        System.out.println("USE\t"+ph.getTurn()+"\t"+ph.getPlayerTurn().getName()+"\t"+who.getName()+"\t"+(spell?"":"ability-")+holdType(sa,spell?c:null)+"\t"+mv+"\t"+ph.getPhase()+"\t"+c.getName()); }
    });
    // -Dsisko.seatLog (Jan 1, 2027, board-model refit): at the end of each full round, every live seat's seat-model inputs
    // (V6Model.seatInputs, exactly what the production model scores). SEAT6\tturn\tplayer\tx1,x2,...
    if(Boolean.getBoolean("sisko.seatLog")) { final int np=game.getRegisteredPlayers().size(); game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void s6(forge.game.event.GameEventTurnPhase e){
        if(e.phase()!=forge.game.phase.PhaseType.END_OF_TURN) return;
        var ph=game.getPhaseHandler(); if(np<1 || ph.getTurn()%np!=0) return;
        for(Player p:game.getRegisteredPlayers()){ if(p.hasLost()) continue;
          try{ double[] x=(double[])Class.forName("forge.ai.V6Model").getMethod("seatInputs",Player.class).invoke(null,p); StringBuilder b=new StringBuilder("SEAT6\t"+ph.getTurn()+"\t"+p.getName()+"\t");
            for(int k=0;k<x.length;k++){ if(k>0) b.append(','); b.append(String.format(java.util.Locale.ROOT,"%.4g",x[k])); }
            System.out.println(b); }catch(Exception ex){} } }
    }); }
    if(Boolean.getBoolean("sisko.stateLog")) game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void sPhase(forge.game.event.GameEventTurnPhase e){
        if(e.phase()!=forge.game.phase.PhaseType.END_OF_TURN) return;
        var ph=game.getPhaseHandler(); StringBuilder b=new StringBuilder("STATE\t"+ph.getTurn()+"\t"+ph.getPlayerTurn().getName());
        for(Player p:game.getRegisteredPlayers()){ int pw=0, other=0;
          int unt=0; for(var c:p.getCardsIn(forge.game.zone.ZoneType.Battlefield)){ if(c.isUntapped() && !c.getManaAbilities().isEmpty()) unt++; if(c.isCreature()) pw+=Math.max(0,c.getNetPower()); else if(!c.isLand()) other++; }
          b.append("\t").append(p.getName()).append(' ').append(p.getLife()).append(' ').append(p.getCardsIn(forge.game.zone.ZoneType.Hand).size())
           .append(' ').append(p.getLandsInPlay().size()).append(' ').append(p.getCreaturesInPlay().size()).append(' ').append(pw)
           .append(' ').append(other).append(' ').append(p.hasLost()?1:0).append(' ').append(unt);
          // v2 fields: castable cards in hand (mana value <= mana sources + 1), evasive power (flying, trample, menace,
          // unblockable, shadow, horsemanship), engines (permanents with a battlefield trigger), commander casts so far,
          // the most commander damage taken from one commander
          int srcs=0; for(var c:p.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(!c.getManaAbilities().isEmpty()) srcs++;
          int cast=0; for(var c:p.getCardsIn(forge.game.zone.ZoneType.Hand)) if(!c.isLand() && c.getCMC()<=srcs+1) cast++;
          int ev=0, eng=0; int[] ek=new int[6]; for(var c:p.getCardsIn(forge.game.zone.ZoneType.Battlefield)){
            if(c.isCreature() && (c.hasKeyword(forge.game.keyword.Keyword.FLYING)||c.hasKeyword(forge.game.keyword.Keyword.TRAMPLE)||c.hasKeyword(forge.game.keyword.Keyword.MENACE)||c.hasKeyword(forge.game.keyword.Keyword.SHADOW)||c.hasKeyword(forge.game.keyword.Keyword.HORSEMANSHIP)||c.hasKeyword("Unblockable"))) ev+=Math.max(0,c.getNetPower());
            boolean rep=false; for(var t:c.getTriggers()){ if(!t.getParamOrDefault("TriggerZones","Battlefield").contains("Battlefield")) continue;
              String vc=t.getParamOrDefault("ValidCard",""), m=t.getMode().name(), dst=t.getParamOrDefault("Destination",""), org=t.getParamOrDefault("Origin","");
              if(vc.contains("Card.Self") && ("ChangesZone".equals(m) || "SpellCast".equals(m))) continue;   // one-time: its own enter or cast trigger
              rep=true; int k = "ChangesZone".equals(m) && "Battlefield".equals(dst) ? 0 : "SpellCast".equals(m) ? 1 : "Phase".equals(m) ? 2
                : "ChangesZone".equals(m) && "Battlefield".equals(org) ? 3 : m.startsWith("Attack") ? 4 : 5; ek[k]++; }
            if(rep) eng++; }
          int cc=0; for(var c:p.getCommanders()) cc+=p.getCommanderCast(c);
          int cd=0; for(var en:p.getCommanderDamage()) cd=Math.max(cd,en.getValue());
          b.append(' ').append(cast).append(' ').append(ev).append(' ').append(eng).append(' ').append(cc).append(' ').append(cd);
          for(int k=0;k<6;k++) b.append(' ').append(ek[k]);
          // v4 fields (Dec 20, user's simple model): toughness; untapped creatures at the end of this turn (= blockers on the
          // opponents' turns) and their toughness; untapped flying/reach blockers and their toughness; flying power;
          // unblockable-ish power (shadow, horsemanship, can't be blocked); creatures with each keyword (flying reach trample
          // menace deathtouch lifelink haste vigilance hexproof-or-ward indestructible); lands in hand; cards drawn and
          // discarded so far this game
          int tou=0,ub=0,ubT=0,ua=0,uaT=0,flyP=0,unbP=0; int[] kw=new int[10];
          var K=new forge.game.keyword.Keyword[]{forge.game.keyword.Keyword.FLYING,forge.game.keyword.Keyword.REACH,forge.game.keyword.Keyword.TRAMPLE,forge.game.keyword.Keyword.MENACE,forge.game.keyword.Keyword.DEATHTOUCH,forge.game.keyword.Keyword.LIFELINK,forge.game.keyword.Keyword.HASTE,forge.game.keyword.Keyword.VIGILANCE,forge.game.keyword.Keyword.HEXPROOF,forge.game.keyword.Keyword.INDESTRUCTIBLE};
          for(var c:p.getCreaturesInPlay()){ int t=Math.max(0,c.getNetToughness()), pw0=Math.max(0,c.getNetPower()); tou+=t;
            boolean fly=c.hasKeyword(forge.game.keyword.Keyword.FLYING), air=fly||c.hasKeyword(forge.game.keyword.Keyword.REACH);
            if(fly) flyP+=pw0; if(c.hasKeyword(forge.game.keyword.Keyword.SHADOW)||c.hasKeyword(forge.game.keyword.Keyword.HORSEMANSHIP)||c.hasKeyword("Unblockable")) unbP+=pw0;
            if(c.isUntapped()){ ub++; ubT+=t; if(air){ ua++; uaT+=t; } }
            for(int k=0;k<K.length;k++) if(c.hasKeyword(K[k]) || k==8 && c.hasKeyword(forge.game.keyword.Keyword.WARD)) kw[k]++; }
          int lih=0; for(var c:p.getCardsIn(forge.game.zone.ZoneType.Hand)) if(c.isLand()) lih++;
          b.append(' ').append(tou).append(' ').append(ub).append(' ').append(ubT).append(' ').append(ua).append(' ').append(uaT)
           .append(' ').append(flyP).append(' ').append(unbP);
          for(int k=0;k<10;k++) b.append(' ').append(kw[k]);
          b.append(' ').append(lih).append(' ').append(drawn.getOrDefault(p.getName(),0)).append(' ').append(discarded.getOrDefault(p.getName(),0));
          // v6 fields (Dec 22): poison counters; total mana value of nonland, nontoken permanents; commanders on the
          // battlefield; nonland permanents with static abilities (anthems, cost reducers, doublers) and with non-mana
          // activated abilities; planeswalker loyalty; power of creatures with each keyword (same 10 as above); power on
          // same-creature pairs: deathtouch+trample, flying+deathtouch, lifelink with flying or trample; double strike
          // power; infect/toxic power; castable answers held (instants/flash in hand with mana value <= untapped mana
          // sources, or free): counter, removal, protect, fog
          int mvSum=0, cmdBf=0, stat=0, act=0, loy=0; int[] kwP=new int[10]; int dtTr=0, flDt=0, llEv=0, dsP=0, infP=0;
          for(var c:p.getCardsIn(forge.game.zone.ZoneType.Battlefield)){ if(c.isLand()) continue;
            if(!c.isToken()) mvSum+=c.getCMC(); if(c.isCommander()) cmdBf++;
            if(!c.getStaticAbilities().isEmpty()) stat++;
            boolean a=false; for(var x:c.getSpellAbilities()) if(x.isActivatedAbility() && !x.isManaAbility()){ a=true; break; } if(a) act++;
            if(c.isPlaneswalker()) loy+=Math.max(0,c.getCurrentLoyalty());
            if(c.isCreature()){ int pw0=Math.max(0,c.getNetPower());
              for(int k=0;k<K.length;k++) if(c.hasKeyword(K[k]) || k==8 && c.hasKeyword(forge.game.keyword.Keyword.WARD)) kwP[k]+=pw0;
              boolean dt=c.hasKeyword(forge.game.keyword.Keyword.DEATHTOUCH), trm=c.hasKeyword(forge.game.keyword.Keyword.TRAMPLE), fl=c.hasKeyword(forge.game.keyword.Keyword.FLYING);
              if(dt&&trm) dtTr+=pw0; if(fl&&dt) flDt+=pw0; if(c.hasKeyword(forge.game.keyword.Keyword.LIFELINK)&&(fl||trm)) llEv+=pw0;
              if(c.hasKeyword(forge.game.keyword.Keyword.DOUBLE_STRIKE)) dsP+=pw0;
              if(c.hasKeyword(forge.game.keyword.Keyword.INFECT) || c.hasKeyword(forge.game.keyword.Keyword.TOXIC)) infP+=pw0; } }
          int hc=0,hr=0,hp=0,hf=0;
          for(var c:p.getCardsIn(forge.game.zone.ZoneType.Hand)){ if(c.isLand() || !(c.isInstant() || c.hasKeyword(forge.game.keyword.Keyword.FLASH))) continue;
            forge.game.spellability.SpellAbility sp=null; boolean free=false;
            for(var x:c.getSpellAbilities()){ if(x.isSpell()){ sp=x; break; } }
            // free: an alternative cost of 0 (e.g. "if you control a commander, cast it without paying its mana cost")
            for(var st:c.getStaticAbilities()) if("AlternativeCost".equals(st.getParamOrDefault("Mode","")) && "0".equals(st.getParamOrDefault("Cost","").trim()) && cmdBf>0) free=true;
            if(sp==null || !(free || c.getCMC()<=unt)) continue; String t=holdType(sp,c);
            if("counter".equals(t)) hc++; else if("removal".equals(t)) hr++; else if("protect".equals(t)) hp++; else if("fog".equals(t)) hf++; }
          b.append(' ').append(p.getPoisonCounters()).append(' ').append(mvSum).append(' ').append(cmdBf).append(' ').append(stat).append(' ').append(act).append(' ').append(loy);
          for(int k=0;k<10;k++) b.append(' ').append(kwP[k]);
          b.append(' ').append(dtTr).append(' ').append(flDt).append(' ').append(llEv).append(' ').append(dsP).append(' ').append(infP)
           .append(' ').append(hc).append(' ').append(hr).append(' ').append(hp).append(' ').append(hf);
          // v7 fields (Dec 22): pieces the closest known combo lacks (9 = none known); mana production (sum over mana
          // permanents of the most one ability makes); library size; graveyard size, creatures in it and their total
          // mana value; graveyard focus of the deck (share of the deck's cards that use the graveyard, per mille) and such
          // cards in hand or on the battlefield now; equipment and auras attached to own creatures; +1/+1-type counters
          // on own creatures; creature tokens and their power; monarch; initiative
          int combo=forge.ai.ComboShortcut.closestComboMissing(p);
          int manaProd=0; for(var c:p.getCardsIn(forge.game.zone.ZoneType.Battlefield)){ int best=0;
            for(var ma:c.getManaAbilities()){ int amt=1; try{ amt=Integer.parseInt(ma.getParamOrDefault("Amount","1").trim()); }catch(RuntimeException ex){ amt=1; }
              String prod=ma.getParamOrDefault("Produced",""); int sym=prod.isEmpty()||prod.startsWith("Combo")||prod.startsWith("Any")?1:Math.max(1,prod.trim().split(" +").length);
              best=Math.max(best,amt*sym); }
            manaProd+=best; }
          int gy=p.getCardsIn(forge.game.zone.ZoneType.Graveyard).size(), gyCre=0, gyCreMv=0;
          for(var c:p.getCardsIn(forge.game.zone.ZoneType.Graveyard)) if(c.isCreature()){ gyCre++; gyCreMv+=c.getCMC(); }
          int lib=p.getCardsIn(forge.game.zone.ZoneType.Library).size();
          int focus=GY_FOCUS.computeIfAbsent(game.getId()+":"+p.getName(), k->{ int all=0, use=0; for(var c:game.getCardsInGame()) if(c.getOwner()==p && !c.isToken()){ all++; if(usesGraveyard(c)) use++; } return all==0?0:1000*use/all; });
          int gyNow=0; for(var z:new forge.game.zone.ZoneType[]{forge.game.zone.ZoneType.Hand,forge.game.zone.ZoneType.Battlefield}) for(var c:p.getCardsIn(z)) if(usesGraveyard(c)) gyNow++;
          int attached=0, ctrs=0, tok=0, tokP=0;
          for(var c:p.getCreaturesInPlay()){ for(var a:c.getAttachedCards()) if(a.isEquipment()||a.isAura()) attached++;
            ctrs+=c.getCounters(forge.game.card.CounterEnumType.P1P1); if(c.isToken()){ tok++; tokP+=Math.max(0,c.getNetPower()); } }
          b.append(' ').append(combo).append(' ').append(manaProd).append(' ').append(lib).append(' ').append(gy).append(' ').append(gyCre).append(' ').append(gyCreMv)
           .append(' ').append(focus).append(' ').append(gyNow).append(' ').append(attached).append(' ').append(ctrs).append(' ').append(tok).append(' ').append(tokP)
           .append(' ').append(p.isMonarch()?1:0).append(' ').append(p.hasInitiative()?1:0); }
        System.out.println(b); } });
      // TM (Dec 28, 2026): a turn marker for trace analysis (-Dsisko.turnMark=true): "TM\t<turn>\t<round>"
      if(Boolean.getBoolean("sisko.turnMark")) game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void tm(forge.game.event.GameEventTurnBegan e){
        int t=game.getPhaseHandler().getTurn(); System.out.println("TM\t"+t+"\t"+String.format("%.2f", (double)t/Math.max(1,game.getRegisteredPlayers().size()))); } });
      if(Boolean.getBoolean("sisko.ctrDebug")) game.subscribeToEvents(new Object(){ int n=0;
        @com.google.common.eventbus.Subscribe public void castDbg(forge.game.event.GameEventSpellAbilityCast e){ if(n++<5) System.out.println("CASTDBG\t"+e.sa()); }
        @com.google.common.eventbus.Subscribe public void anyDbg(forge.game.event.GameEvent e){ if(n<5 && e.getClass().getSimpleName().contains("Cast")) System.out.println("ANYDBG\t"+e.getClass().getName()); } });
      if(auditDeck!=null) game.subscribeToEvents(new Object(){
        boolean mine(forge.game.card.Card c){ return c!=null && !c.isToken() && !c.isCommander() && !c.isFaceDown() && c.getName()!=null && !c.getName().isEmpty() && c.getOwner()!=null && c.getOwner().getName().equals(auditDeck); }
        @com.google.common.eventbus.Subscribe public void sTurn(forge.game.event.GameEventTurnBegan e){
          for(Player p:game.getRegisteredPlayers()) if(p.getName().equals(auditDeck)){
            if(e.turnOwner().toString().contains(p.getName())) seenT[0]++;
            if(!seenGo[0]){ seenGo[0]=true; for(var c:p.getCardsIn(forge.game.zone.ZoneType.Hand)) if(mine(c)){ seenA.putIfAbsent(c.getName(),seenT[0]); keptHand.add(c.getName()); }
              for(var c:p.getCardsIn(forge.game.zone.ZoneType.Library)) libOrder.add(mine(c) ? c.getName() : "-"); } } }
        @com.google.common.eventbus.Subscribe public void sZone(forge.game.event.GameEventCardChangeZone e){
          if(!seenGo[0] || e.to()==null || e.card()==null) return;
          forge.game.card.Card c=game.findById(e.card().getId()); if(!mine(c)) return;
          var z=e.to().zoneType();
          if(z==forge.game.zone.ZoneType.Hand || z==forge.game.zone.ZoneType.Battlefield || z==forge.game.zone.ZoneType.Stack) seenA.putIfAbsent(c.getName(),seenT[0]); }
        // CTR (Dec 28, 2026): what the ranked deck's counterspells hit, and which counter rule called it worth a card.
        // CTRO: an opponent's spell cast while the ranked deck holds a counterspell (what it could have countered, and
        // whether the rule would call it worth it), so held counters can be compared with what came by.
        String ctrKind(forge.game.card.Card h){ if(h==null) return "?"; if(h.isCreature()) return "creature"; if(h.isPlaneswalker()) return "planeswalker";
          if(h.isInstant()) return "instant"; if(h.isSorcery()) return "sorcery"; if(h.isArtifact()) return "artifact"; if(h.isEnchantment()) return "enchantment"; if(h.isBattle()) return "battle"; return "other"; }
        String ctrWhy(Player ai, forge.game.spellability.SpellAbility t){
          if(t==null) return "ability";
          for(var s2=t; s2!=null; s2=s2.getSubAbility()){ var api=s2.getApi();
            if(api==forge.game.ability.ApiType.DestroyAll || api==forge.game.ability.ApiType.DamageAll || api==forge.game.ability.ApiType.ChangeZoneAll || api==forge.game.ability.ApiType.SacrificeAll) return "wipe";
            if(api==forge.game.ability.ApiType.WinsGame || api==forge.game.ability.ApiType.LosesGame || api==forge.game.ability.ApiType.AddTurn) return "game";
            if(api==forge.game.ability.ApiType.Counter) return "counter";
            for(Object o:s2.getTargets()){ if(o==ai) return "aims-at-us:player";
              if(o instanceof forge.game.card.Card c && ai.equals(c.getController())) return "aims-at-us:"+(c.isToken()?"token":c.isCommander()?"commander":c.isCreature()?"creature":c.isLand()?"land":"permanent");
              if(o instanceof forge.game.spellability.SpellAbility x && ai.equals(x.getActivatingPlayer())) return "aims-at-us:spell"; } }
          var h=t.getHostCard(); if(h==null) return "nohost";
          if(h.isCommander()) return "commander"; if(h.isPlaneswalker()) return "planeswalker";
          boolean w=false; try { w=forge.ai.CounterWorth.worth(ai,t); } catch(Throwable x){ }
          if(h.isCreature()) return w?"creature-threat":"creature-small";
          return h.isPermanent() ? (w?"permanent-3+":"permanent-minor") : (w?"spell-4+":"spell-small"); }
        // Dec 30, 2026 (counter diagnostic): board size as the total mana value of nonland permanents, ours and the
        // living opponents' average, appended to CTRO lines ([9], [10]) to judge wipes let through.
        int boardMV(Player p){ int t=0; for(var c:p.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(!c.isLand()) t+=c.getCMC(); return t; }
        int oppBoardMV(Player me2){ int t=0, n=0; for(Player o:game.getRegisteredPlayers()){ if(o==me2 || o.hasLost()) continue; t+=boardMV(o); n++; } return n==0?0:Math.round((float)t/n); }
        boolean isCtr(forge.game.card.Card c){ if(c==null) return false; for(var x:c.getSpellAbilities()) if(x.isSpell() && x.getApi()==forge.game.ability.ApiType.Counter) return true; return false; }
        int ctrErr=0, ctrDbg=0;
        @com.google.common.eventbus.Subscribe public void sCtr(forge.game.event.GameEventSpellAbilityCast e){
          try { sCtr0(e); } catch(Throwable x){ if(ctrErr++<3) System.out.println("CTRERR\t"+x); } }
        void sCtr0(forge.game.event.GameEventSpellAbilityCast e){
          if(Boolean.getBoolean("sisko.ctrDebug") && ctrDbg++<6) System.out.println("CTRDBG\tgo="+seenGo[0]+" sa="+(e.sa()==null?"null":e.sa().getId())+" stack="+game.getStack().size());
          if(!seenGo[0] || e.sa()==null) return; forge.game.spellability.SpellAbility sa=null;
          for(var si:game.getStack()){ var x=si.getSpellAbility(); if(x!=null && x.getId()==e.sa().getId()){ sa=x; break; } }
          if(Boolean.getBoolean("sisko.ctrDebug") && ctrDbg<12){ ctrDbg++; System.out.println("CTRDBG2\tfound="+(sa!=null)+(sa==null?"":" who="+sa.getActivatingPlayer()+" api="+sa.getApi()+" host="+sa.getHostCard())); }
          if(sa==null || sa.getActivatingPlayer()==null || sa.getHostCard()==null || sa.isManaAbility()) return;
          Player who=sa.getActivatingPlayer(); Player me=null; for(Player p:game.getRegisteredPlayers()) if(p.getName().equals(auditDeck)) me=p; if(me==null) return;
          int turn=game.getPhaseHandler().getTurn();
          if(who==me && sa.isSpell() && sa.getApi()==forge.game.ability.ApiType.Counter && mine(sa.getHostCard())){
            for(var t:sa.getTargets().getTargetSpells()){ var h=t.getHostCard();
              System.out.println("CTR\t"+turn+"\t"+sa.getHostCard().getName()+"\t"+(h==null?"?":h.getName())+"\t"+(h==null?-1:h.getCMC())+"\t"+ctrKind(h)+"\t"+ctrWhy(me,t)+"\t"+(sa.getPayingMana().isEmpty()?"free":"paid")+"\t"+(t.getActivatingPlayer()==null?"?":t.getActivatingPlayer().getName().equals(auditDeck)?"self":"opp")); }
            return; }
          if(who!=me && who.isOpponentOf(me) && sa.isSpell()){
            List<String> held=new ArrayList<>(); for(var c:me.getCardsIn(forge.game.zone.ZoneType.Hand)) if(mine(c) && isCtr(c)) held.add(c.getName());
            if(held.isEmpty()) return;
            int unt=0; for(var c:me.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(c.isUntapped() && !c.getManaAbilities().isEmpty()) unt++;
            boolean cmdr=false; for(var c:me.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(c.isCommander()) cmdr=true;
            var h=sa.getHostCard();
            System.out.println("CTRO\t"+turn+"\t"+String.join("|",held)+"\t"+h.getName()+"\t"+h.getCMC()+"\t"+ctrKind(h)+"\t"+ctrWhy(me,sa)+"\t"+unt+"\t"+(cmdr?1:0)+"\t"+boardMV(me)+"\t"+oppBoardMV(me)); } } });
      // every seat (-Dallseats): the same kept hand + cards seen as above, for each player, so one game feeds every deck's
      // Rank and par can come from the same games ("HANDP\t<player>\t..." and "SEENP\t<player>\t<card>~<own turn>..." lines)
      final Map<String,Map<String,Integer>> seenP=new LinkedHashMap<>(); final Map<String,List<String>> handP=new LinkedHashMap<>();
      final Map<String,Integer> turnP=new HashMap<>(); final boolean[] goP={false};
      // usage (-Dallseats): first turn each card was cast or put onto the battlefield, and how many times its (non-mana)
      // abilities were activated ("USEP\t<player>\t<card>~<turn used or ->~<activations>"): drawn-but-never-used flags AI gaps
      final Map<String,Map<String,Integer>> usedP=new LinkedHashMap<>(); final Map<String,Map<String,Integer>> actsP=new LinkedHashMap<>(); final Map<String,int[]> cmdrP=new LinkedHashMap<>(); final Map<String,Integer> burnP=new LinkedHashMap<>();
      // every seat (-Dallseats), Dec 30, 2026 (user: "use deck values for the prior"): each player's library order before the
      // opening hand is dealt ("DEALP\t<player>\t<card>..." top first, '-' = token/commander/unnamed), so database runs give
      // every pool deck reach-curve In Deck values, free of mulligan bias. Logging only.
      final Map<String,List<String>> dealP=new LinkedHashMap<>();
      if(System.getProperty("allseats")!=null) game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void dealP(forge.game.event.GameEventGameStarted e){
        if(!dealP.isEmpty()) return;
        for(Player p:game.getRegisteredPlayers()){ var dl=new ArrayList<String>();
          for(var c:p.getCardsIn(forge.game.zone.ZoneType.Library)) dl.add(c!=null && !c.isToken() && !c.isCommander() && c.getName()!=null && !c.getName().isEmpty() ? c.getName() : "-");
          dealP.put(p.getName(),dl); } } });
      if(System.getProperty("allseats")!=null) game.subscribeToEvents(new Object(){
        String owner(forge.game.card.Card c){ return (c!=null && !c.isToken() && !c.isCommander() && !c.isFaceDown() && c.getName()!=null && !c.getName().isEmpty() && c.getOwner()!=null) ? c.getOwner().getName() : null; }
        @com.google.common.eventbus.Subscribe public void pTurn(forge.game.event.GameEventTurnBegan e){
          for(Player p:game.getRegisteredPlayers()) if(e.turnOwner().toString().contains(p.getName())) turnP.merge(p.getName(),1,Integer::sum);
          if(!goP[0]){ goP[0]=true;
            for(Player p:game.getRegisteredPlayers()){ var sm=seenP.computeIfAbsent(p.getName(),k->new LinkedHashMap<>()); var hl=handP.computeIfAbsent(p.getName(),k->new ArrayList<>());
              for(var c:p.getCardsIn(forge.game.zone.ZoneType.Hand)) if(p.getName().equals(owner(c))){ sm.putIfAbsent(c.getName(),turnP.getOrDefault(p.getName(),0)); hl.add(c.getName()); } } } }
        @com.google.common.eventbus.Subscribe public void pZone(forge.game.event.GameEventCardChangeZone e){
          if(!goP[0] || e.to()==null || e.card()==null) return;
          forge.game.card.Card c=game.findById(e.card().getId()); String o=owner(c); if(o==null) return;
          var z=e.to().zoneType();
          if(z==forge.game.zone.ZoneType.Hand || z==forge.game.zone.ZoneType.Battlefield || z==forge.game.zone.ZoneType.Stack)
            seenP.computeIfAbsent(o,k->new LinkedHashMap<>()).putIfAbsent(c.getName(),turnP.getOrDefault(o,0));
          if(z==forge.game.zone.ZoneType.Battlefield || z==forge.game.zone.ZoneType.Stack)
            usedP.computeIfAbsent(o,k->new LinkedHashMap<>()).putIfAbsent(c.getName(),turnP.getOrDefault(o,0)); }
        // -Dsisko.debugTurns (Dec 13, 2026): how the audited deck uses its turns and how it gets hurt. TURN at the end of each
        // of its turns: turn no, life, hand, lands, untapped mana sources, creatures, spells cast, mana value cast.
        // HELD at the end of the turn before ours: untapped mana sources and hand (mana held through the round).
        // DMG for every damage it takes: dealer (opp/self), amount, combat or not.
        final int[] tSpells={0,0,0};
        @com.google.common.eventbus.Subscribe public void tTurn(forge.game.event.GameEventTurnBegan e){
          if(!Boolean.getBoolean("sisko.debugTurns") || auditDeck==null) return;
          if(e.turnOwner()!=null && e.turnOwner().toString().contains(auditDeck)){ tSpells[0]=0; tSpells[1]=0; tSpells[2]++; } }
        @com.google.common.eventbus.Subscribe public void tCast(forge.game.event.GameEventSpellAbilityCast e){
          if(!Boolean.getBoolean("sisko.debugTurns") || auditDeck==null || e.sa()==null || !e.sa().isSpell() || e.sa().getHostCard()==null) return;
          forge.game.card.Card c=game.findById(e.sa().getHostCard().getId()); if(c==null || c.getOwner()==null || !c.getOwner().getName().equals(auditDeck)) return;
          if(game.getPhaseHandler().isPlayerTurn(c.getOwner())){ tSpells[0]++; tSpells[1]+=c.getCMC(); } }
        @com.google.common.eventbus.Subscribe public void tPhase(forge.game.event.GameEventTurnPhase e){
          if(!Boolean.getBoolean("sisko.debugTurns") || auditDeck==null || e.phase()!=forge.game.phase.PhaseType.END_OF_TURN) return;
          Player me=null; for(Player p:game.getPlayers()) if(p.getName().equals(auditDeck)) me=p; if(me==null || me.hasLost()) return;
          int untapped=0; for(var c:me.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(c.isUntapped() && !c.getManaAbilities().isEmpty()) untapped++;
          int lands=me.getLandsInPlay().size(), hand=me.getCardsIn(forge.game.zone.ZoneType.Hand).size(), cr=me.getCreaturesInPlay().size();
          var ph=game.getPhaseHandler();
          // spells left in hand at the end of our turn that the untapped sources could pay by amount but not by color (mana tapping)
          int stuck=0, castable=0;
          if(ph.isPlayerTurn(me)) for(var hc:me.getCardsIn(forge.game.zone.ZoneType.Hand)){ if(hc.isLand() || hc.getCMC()>untapped || hc.getCMC()==0) continue;
            for(var hs:hc.getSpellAbilities()) if(hs.isSpell()){ hs.setActivatingPlayer(me); try{ if(forge.ai.ComputerUtilMana.canPayManaCost(hs,me,0,false)) castable++; else stuck++; }catch(RuntimeException ex){} break; } }
          // a mana-positive spell (Sol Ring, a ritual) still in hand that would have paid for another spell in hand this turn:
          // sources = every mana source we control; cast first, it would have taken us to sources+net (Dec 14, 2026)
          int manaMissed=0;
          if(ph.isPlayerTurn(me)){ int sources=0; for(var c:me.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(!c.getManaAbilities().isEmpty()) sources++;
            for(var hc:me.getCardsIn(forge.game.zone.ZoneType.Hand)) for(var hs:hc.getSpellAbilities()) if(hs.isSpell()){
              int net=netMana(hs);
              if(net>0 && hc.getCMC()<=sources) for(var other:me.getCardsIn(forge.game.zone.ZoneType.Hand)) if(other!=hc && !other.isLand() && other.getCMC()>sources && other.getCMC()<=sources+net){ manaMissed=1; break; }
              break; } }
          if(ph.isPlayerTurn(me)) System.out.println("TURN\t"+auditDeck+"\t"+tSpells[2]+"\t"+me.getLife()+"\t"+hand+"\t"+lands+"\t"+untapped+"\t"+cr+"\t"+tSpells[0]+"\t"+tSpells[1]+"\t"+stuck+"\t"+castable+"\t"+manaMissed);
          // -Dsisko.debugBoard (Dec 16, 2026): what the audited deck held and faced at the end of its turn, for reading misplays:
          // hand (* = payable now), graveyard instants/sorceries, own nonland permanents, each opponent's life and creature power
          if(Boolean.getBoolean("sisko.debugBoard") && ph.isPlayerTurn(me)){ StringBuilder b=new StringBuilder("BOARD\t"+auditDeck+"\t"+tSpells[2]+"\thand=");
            for(var hc:me.getCardsIn(forge.game.zone.ZoneType.Hand)){ boolean pay=false; if(!hc.isLand()) for(var hs:hc.getSpellAbilities()) if(hs.isSpell()){ hs.setActivatingPlayer(me); try{ pay=forge.ai.ComputerUtilMana.canPayManaCost(hs,me,0,false);}catch(RuntimeException ex){} break; }
              b.append(hc.getName()).append(pay?"*":"").append(";"); }
            b.append("\tgy="); for(var gc:me.getCardsIn(forge.game.zone.ZoneType.Graveyard)) if(gc.isInstant()||gc.isSorcery()) b.append(gc.getName()).append(";");
            b.append("\tbf="); for(var bc:me.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(!bc.isLand()) b.append(bc.getName()).append(bc.isTapped()?"(T)":"").append(bc.isCreature()?"["+bc.getNetPower()+"/"+bc.getNetToughness()+"]":"").append(";");
            b.append("\topp="); for(Player o:me.getOpponents()){ int pw=0; for(var oc:o.getCreaturesInPlay()) pw+=Math.max(0,oc.getNetPower()); b.append(o.getName()).append(":").append(o.getLife()).append("/").append(pw).append(" "); }
            System.out.println(b); }
          else if(ph.isPlayerNextTurn(me)) System.out.println("HELD\t"+auditDeck+"\t"+tSpells[2]+"\t"+untapped+"\t"+lands+"\t"+hand); }
        @com.google.common.eventbus.Subscribe public void tDmg(forge.game.event.GameEventPlayerDamaged e){
          if(!Boolean.getBoolean("sisko.debugTurns") || auditDeck==null || e.target()==null || !e.target().toString().contains(auditDeck)) return;
          forge.game.card.Card src=e.source()==null?null:game.findById(e.source().getId());
          String who=src==null||src.getController()==null?"?":(src.getController().getName().equals(auditDeck)?"self":"opp");
          System.out.println("DMG\t"+auditDeck+"\t"+tSpells[2]+"\t"+who+"\t"+e.amount()+"\t"+(e.combat()?"combat":"noncombat")+"\t"+(src==null?"?":src.isCreature()?"creature":"other")); }
        // -Dsisko.debugInstants (Dec 13, 2026): an opponent's board wipe or big spell (MV 5+) cast while the audited deck holds
        // an answer: THREAT deck kind spell untappedManaSources answersInHand (counterspells / protection, by name)
        @com.google.common.eventbus.Subscribe public void pThreat(forge.game.event.GameEventSpellAbilityCast e){
          if(!Boolean.getBoolean("sisko.debugInstants") || auditDeck==null || e.sa()==null || !e.sa().isSpell() || e.sa().getHostCard()==null) return;
          forge.game.spellability.SpellAbility sa=null;
          for(var si:game.getStack()){ var x=si.getSpellAbility(); if(x!=null && x.getId()==e.sa().getId()){ sa=x; break; } }
          if(sa==null || sa.getHostCard()==null || sa.getActivatingPlayer()==null || sa.getActivatingPlayer().getName().equals(auditDeck)) return;
          Player me=null; for(Player p:game.getPlayers()) if(p.getName().equals(auditDeck)) me=p; if(me==null) return;
          var api=sa.getApi(); boolean wipe=api==forge.game.ability.ApiType.DestroyAll || api==forge.game.ability.ApiType.DamageAll || api==forge.game.ability.ApiType.SacrificeAll || api==forge.game.ability.ApiType.ChangeZoneAll;
          int mv=sa.getHostCard().getCMC(); if(!wipe && mv<5) return;
          int mine=0; for(var c:me.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(c.isCreature()) mine++;
          if(wipe && mine==0) return;
          int open=0; for(var c:me.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(c.isUntapped() && !c.getManaAbilities().isEmpty()) open++;
          StringBuilder ans=new StringBuilder();
          for(var c:me.getCardsIn(forge.game.zone.ZoneType.Hand)) if(c.isInstant() || c.hasKeyword(forge.game.keyword.Keyword.FLASH)) for(var s2:c.getSpellAbilities()){
            var a2=s2.getApi(); if(a2==null) continue;
            boolean counter=a2==forge.game.ability.ApiType.Counter, protect=wipe && (a2==forge.game.ability.ApiType.PumpAll || a2==forge.game.ability.ApiType.Phases || a2==forge.game.ability.ApiType.Effect || a2==forge.game.ability.ApiType.Pump);
            if((counter || protect) && c.getCMC()<=open){ ans.append(c.getName()).append(counter?"~counter":"~protect").append(";"); break; } }
          if(ans.length()>0) System.out.println("THREAT\t"+auditDeck+"\t"+(wipe?"wipe":"big")+"\t"+sa.getHostCard().getName()+"\t"+open+"\t"+ans);
        }
        @com.google.common.eventbus.Subscribe public void pInst(forge.game.event.GameEventSpellAbilityCast e){
          // -Dsisko.debugInstants (Dec 13, 2026): every instant and sorcery the audited deck casts, with timing and targets,
          // to see how the pilot uses interaction: INST deck card api phase ownTurn respondingTo targets
          if(!Boolean.getBoolean("sisko.debugInstants") || auditDeck==null || e.sa()==null || !e.sa().isSpell() || e.sa().getHostCard()==null) return;
          forge.game.spellability.SpellAbility sa=null; forge.game.spellability.SpellAbility other=null;
          for(var si:game.getStack()){ var x=si.getSpellAbility(); if(x==null) continue;
            if(sa==null && x.getId()==e.sa().getId()) sa=x; else if(other==null) other=x; }
          if(sa==null || sa.getHostCard()==null) return;
          forge.game.card.Card c=sa.getHostCard(); if(c.getOwner()==null || !c.getOwner().getName().equals(auditDeck) || !(c.isInstant() || c.isSorcery())) return;
          Player me=c.getOwner(); var ph=game.getPhaseHandler(); StringBuilder t=new StringBuilder();
          for(forge.game.spellability.SpellAbility s2=sa; s2!=null; s2=s2.getSubAbility()){
            for(forge.game.card.Card x:s2.getTargets().getTargetCards()) t.append(x.getName()).append("~").append(x.getController()==me?"mine":"opp").append("~mv").append(x.getCMC()).append("~p").append(x.isCreature()?x.getNetPower():-1).append(";");
            for(Player x:s2.getTargets().getTargetPlayers()) t.append("player~").append(x==me?"mine":"opp").append(";");
            for(forge.game.spellability.SpellAbility x:s2.getTargets().getTargetSpells()) t.append("spell:").append(x.getHostCard()==null?"?":x.getHostCard().getName()).append("~").append(x.getActivatingPlayer()==me?"mine":"opp").append("~mv").append(x.getPayCosts()==null?0:x.getPayCosts().getTotalMana().getCMC()).append(";"); }
          String resp="none"; if(other!=null && other.getHostCard()!=null) resp=other.getHostCard().getName()+"~"+(other.getActivatingPlayer()==me?"mine":"opp")+"~"+other.getApi();
          // table context (Dec 13, 2026): the leader = the opponent with the most creature power on board, the biggest
          // creature = the opponents' highest-power creature; was the target theirs / it?
          Player lead=null; int lp=-1; forge.game.card.Card big=null;
          for(Player o:game.getPlayers()){ if(o==me) continue; int pw=0; for(var cr:o.getCreaturesInPlay()){ pw+=Math.max(0,cr.getNetPower()); if(big==null || cr.getNetPower()>big.getNetPower()) big=cr; } if(pw>lp){ lp=pw; lead=o; } }
          String ctx="";
          for(forge.game.spellability.SpellAbility s2=sa; s2!=null; s2=s2.getSubAbility()){
            for(forge.game.card.Card x:s2.getTargets().getTargetCards()) if(x.getController()!=me) ctx+=(x.getController()==lead?"leader":"other")+(x==big?"+biggest":"")+(x.isCreature()?"+creature":"+noncreature")+(game.getCombat()!=null && game.getCombat().isAttacking(x)?"+attacking":"")+";";
            for(forge.game.spellability.SpellAbility x:s2.getTargets().getTargetSpells()) if(x.getActivatingPlayer()!=me) ctx+=(x.getActivatingPlayer()==lead?"leader":"other")+"+spell;"; }
          System.out.println("INST\t"+auditDeck+"\t"+c.getName()+"\t"+sa.getApi()+"\t"+ph.getPhase()+"\t"+(ph.isPlayerTurn(me)?"own":"opp")+"\t"+resp+"\t"+t+"\t"+ctx); }
        @com.google.common.eventbus.Subscribe public void pCmdr(forge.game.event.GameEventSpellAbilityCast e){
          // commanders (left out of USEP, which is about the 99): casts, first cast turn and ability activations, per game
          if(e.sa()==null || e.sa().getHostCard()==null) return;
          forge.game.card.Card c=game.findById(e.sa().getHostCard().getId()); if(c==null || !c.isCommander() || c.getOwner()==null) return;
          int[] r=cmdrP.computeIfAbsent(c.getOwner().getName()+"\t"+c.getName(),k->new int[]{0,-1,0});
          if(e.sa().isSpell()){ r[0]++; if(r[1]<0) r[1]=turnP.getOrDefault(c.getOwner().getName(),0); } else r[2]++; }
        @com.google.common.eventbus.Subscribe public void pBurn(forge.game.event.GameEventManaBurn e){
          // life lost to mana burn (Yurlok of Scorch Thrash), per player and game
          if(e.causedLifeLoss() && e.player()!=null) burnP.merge(e.player().getName(),e.amount(),Integer::sum); }
        @com.google.common.eventbus.Subscribe public void pAct(forge.game.event.GameEventSpellAbilityCast e){
          if(!goP[0] || e.sa()==null || e.sa().isSpell() || e.sa().getHostCard()==null) return;
          forge.game.card.Card c=game.findById(e.sa().getHostCard().getId()); String o=owner(c); if(o==null) return;
          actsP.computeIfAbsent(o,k->new LinkedHashMap<>()).merge(c.getName(),1,Integer::sum); } });
      final Map<String,Integer> seen=new LinkedHashMap<>(); final StringBuilder offs=new StringBuilder(); final int[] myTurn={0};
      game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void on(forge.game.event.GameEventTurnBegan e){
        for(Player p:game.getPlayers()) if(p.getName().startsWith("Sisko") && e.turnOwner().toString().contains(p.getName())){ myTurn[0]++;
          offs.append(myTurn[0]).append(":").append(CardLists_count(p)).append(",").append(p.getCardsIn(forge.game.zone.ZoneType.Battlefield).anyMatch(c->c.getName().equals("Captain Benjamin Sisko"))?1:0).append(",").append(p.getLandsInPlay().size()).append(" ");
          for(var c:p.getCardsIn(forge.game.zone.ZoneType.Hand)) seen.putIfAbsent(c.getName(),myTurn[0]);
          for(var c:p.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(!c.isToken()) seen.putIfAbsent(c.getName(),myTurn[0]);
          for(var c:p.getCardsIn(forge.game.zone.ZoneType.Graveyard)) seen.putIfAbsent(c.getName(),myTurn[0]);
          for(var c:p.getCardsIn(forge.game.zone.ZoneType.Exile)) seen.putIfAbsent(c.getName(),myTurn[0]); } } });
      final StringBuilder dil=new StringBuilder(); final int[] gross={0};
      game.subscribeToEvents(new Object(){
        @com.google.common.eventbus.Subscribe public void ph(forge.game.event.GameEventTurnPhase e){
          if(e.phase()==forge.game.phase.PhaseType.END_OF_TURN) for(Player p:game.getPlayers()) if(p.getName().startsWith("Sisko") && game.getPhaseHandler().isPlayerTurn(p)){
            boolean s=p.getCardsIn(forge.game.zone.ZoneType.Battlefield).anyMatch(c->c.getName().equals("Captain Benjamin Sisko"));
            dil.append(myTurn[0]).append(":").append(p.getDilemmasFacedThisTurn()).append(",").append(s?1:0).append(" "); } }
        @com.google.common.eventbus.Subscribe public void cz(forge.game.event.GameEventCardChangeZone e){
          if(e.to()!=null && e.to().zoneType()==forge.game.zone.ZoneType.Battlefield && e.card().isToken() && e.card().getName().contains("Officer") && e.card().getController()!=null && e.card().getController().getName().startsWith("Sisko")) gross[0]++; } });
      // ---- paired mode: identical starting hands/libraries across the two variants ----
      if(System.getProperty("pair")!=null){
        final String[] swap=System.getProperty("swapkey","").split("\\|");
        final int fband=Integer.getInteger("pairBand",0); final long gseed=seed*1000003L+g;
        final boolean[] pdone={false};
        Player.DEALT.clear();
        game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void tb(forge.game.event.GameEventTurnBegan e){
          if(pdone[0]) return; pdone[0]=true;
          for(Player p:game.getRegisteredPlayers()){
            List<forge.game.card.Card> all=new ArrayList<>(); all.addAll(p.getCardsIn(forge.game.zone.ZoneType.Hand)); all.addAll(p.getCardsIn(forge.game.zone.ZoneType.Library));
            Map<String,Integer> cnt=new HashMap<>(); Map<forge.game.card.Card,Long> key=new HashMap<>();
            for(var c:all){ String nm=c.getName(); for(String s:swap) if(s.equals(nm)) nm="#SWAP#"; int k=cnt.merge(nm,1,Integer::sum);
              long h=new Random(gseed ^ (nm+"#"+k+"#"+p.getName().replaceAll("^Sisko.*","ME")).hashCode()*2654435761L).nextLong();
              if(nm.equals("#SWAP#")) h = (fband==0) ? Long.MIN_VALUE : h; key.put(c,h); }
            all.sort(Comparator.comparingLong(key::get));
            int H=7; List<forge.game.card.Card> hand=new ArrayList<>(all.subList(0,Math.min(H,all.size()))); List<forge.game.card.Card> lib=new ArrayList<>(all.subList(Math.min(H,all.size()),all.size()));
            for(var c:hand) if(!c.isInZone(forge.game.zone.ZoneType.Hand)) game.getAction().moveToHand(c,null);
            for(var c:lib) if(c.isInZone(forge.game.zone.ZoneType.Hand)) game.getAction().moveToLibrary(c,0,null);
            // now order the library exactly: move each to bottom in order
            for(var c:lib) game.getAction().moveToLibrary(c,-1,null);
          }
          MyRandom.setRandom(new Random(gseed*31+7));
          } });
        final int[] tk={0}; final StringBuilder d8=new StringBuilder();
        game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void tb2(forge.game.event.GameEventTurnBegan e){ tk[0]++;
          if(tk[0]==33 && d8.length()==0) d8.append(new HashMap<>(Player.DEALT)); } });
        dmgHook[0]=() -> System.out.println("DMG8 "+(d8.length()==0? new HashMap<>(Player.DEALT).toString() : d8)+" | TOTAL "+new HashMap<>(Player.DEALT));
      }
      // ---- stratified placement of the swapped card (paired across the two test decks) ----
      final String strat=System.getProperty("strat"); // "DeckA=CardA;DeckB=CardB"
      final int[] band={-1}; final int[] pos={0};
      if(strat!=null){
        int[] sched={0,0,0,0,0,1,1,2,2,2,3,3,3,3,4,4,4,4,4,4,5,5,5,5,5,5,5,5,5,5};
        band[0]=Integer.getInteger("forceBand",sched[g%sched.length]);
        int[][] rng={{0,6},{1,3},{4,7},{8,12},{13,20},{21,35}};
        pos[0]=rng[band[0]][0]+gr.nextInt(rng[band[0]][1]-rng[band[0]][0]+1);
        final Map<String,String> want=new HashMap<>(); for(String kv:strat.split(";")){ String[] kvp=kv.split("=",2); String[] op=kvp[1].split("\\|"); want.put(kvp[0],op[Math.floorMod(g,op.length)]); } // "A|B|C": packages rotate which card is forced
        { String pf=System.getProperty("plan");
          if(pf!=null && Boolean.getBoolean("early") && g-g0>=Integer.getInteger("tailN0",0) && Integer.getInteger("tailN0",0)>0) waitForPlan(pf,poolFile);
          String pc=pf==null?null:planPick(pf,seed,g);
          if(pc!=null && Boolean.getBoolean("early")){
            // tail Rank: no forcing into the hand. After the mulligans (as the first turn begins, just before the TOP line is
            // logged) the card goes to a random one of the first 10 cards: the kept hand or the next 3 draws (placeEarly)
            earlyCard[0]=pc; earlyRng[0]=new Random(seed*7919L+g);
            System.out.println("EARLY "+pc);
          } else if(pc!=null){ for(String wk:new ArrayList<>(want.keySet())) want.put(wk,pc); System.out.println("FORCE "+pc); } }
        final boolean[] done={false};
        game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void tb(forge.game.event.GameEventTurnBegan e){
          if(done[0]) return; done[0]=true;
          for(Player p:game.getRegisteredPlayers()){ String cn=want.get(p.getName()); if(cn==null) continue;
            forge.game.card.Card card=null;
            for(var c:p.getCardsIn(forge.game.zone.ZoneType.Hand)) if(c.getName().equals(cn)) card=c;
            for(var c:p.getCardsIn(forge.game.zone.ZoneType.Library)) if(c.getName().equals(cn)) card=c;
            if(card==null) continue;
            if(band[0]==0){
              if(card.isInZone(forge.game.zone.ZoneType.Hand)) continue;
              forge.game.card.Card out=null; List<forge.game.card.Card> nl=new ArrayList<>(); for(var c:p.getCardsIn(forge.game.zone.ZoneType.Hand)) if(!c.isLand()) nl.add(c);
              if(nl.isEmpty()) for(var c:p.getCardsIn(forge.game.zone.ZoneType.Hand)) nl.add(c);
              out=nl.get(gr.nextInt(nl.size()));
              game.getAction().moveToHand(card,null); game.getAction().moveToLibrary(out, gr.nextInt(Math.max(1,p.getCardsIn(forge.game.zone.ZoneType.Library).size())), null);
            } else {
              if(card.isInZone(forge.game.zone.ZoneType.Hand)){ // replace it in hand with a random library card
                var lib=new ArrayList<>(p.getCardsIn(forge.game.zone.ZoneType.Library)); var rep=lib.get(gr.nextInt(lib.size()));
                game.getAction().moveToHand(rep,null); }
              int lp=Math.min(pos[0]-1, p.getCardsIn(forge.game.zone.ZoneType.Library).size()-1);
              game.getAction().moveToLibrary(card, Math.max(0,lp), null);
            } } } });
      }
      final Map<Integer,Integer> pactUp=new HashMap<>(); final int[] exits={0,0};
      final String pe=System.getProperty("pactExit");
      if(pe!=null) game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void ph(forge.game.event.GameEventTurnPhase e){
        Player me=null; for(Player p:game.getPlayers()) if(p.getName().equals(pe)) me=p; if(me==null) return;
        var ph=game.getPhaseHandler();
        if(e.phase()==forge.game.phase.PhaseType.UPKEEP && ph.isPlayerTurn(me))
          for(var c:me.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(c.getName().equals("Demonic Pact")||c.getName().equals("Kobayashi Maru Scenario")) pactUp.merge(c.getId(),1,Integer::sum);
        String how=System.getProperty("handoff");
        if(how!=null && e.phase()==forge.game.phase.PhaseType.MAIN1 && ph.isPlayerTurn(me)){
          for(var c:new ArrayList<>(me.getCardsIn(forge.game.zone.ZoneType.Battlefield))) if((c.getName().equals("Demonic Pact")||c.getName().equals("Kobayashi Maru Scenario")) && pactUp.getOrDefault(c.getId(),0)>=3){
            List<forge.game.card.Card> src=new ArrayList<>(); for(var l:me.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(l.isLand() && l.isUntapped()) src.add(l);
            forge.game.card.Card tool=null; boolean puca=false;
            for(var h:me.getCardsIn(forge.game.zone.ZoneType.Hand)) if(h.getName().equals(how) && !how.equals("Puca's Mischief")) tool=h;
            for(var b:me.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(b.getName().equals("Puca's Mischief")) { tool=b; puca=true; }
            Player opp=null; for(Player o:me.getOpponents()) if(!o.hasLost() && (opp==null || o.getLife()>opp.getLife())) opp=o;
            if(tool==null || opp==null || (!puca && src.size()<3)) continue;
            if(!puca){ for(int i=0;i<3;i++) src.get(i).tap(true,null,me); game.getAction().moveToGraveyard(tool,null); }
            else { // take their best nonland permanent with MV <= the pact's MV in exchange
              forge.game.card.Card best=null; for(var oc:opp.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(!oc.isLand() && oc.getCMC()<=c.getCMC() && (best==null || oc.getCMC()>best.getCMC())) best=oc;
              if(best!=null){ best.addTempController(me, game.getNextTimestamp()); game.getAction().controllerChangeZoneCorrection(best); } }
            c.addTempController(opp, game.getNextTimestamp()); game.getAction().controllerChangeZoneCorrection(c); exits[0]++;
            System.out.println("    HANDOFF "+c.getName()+" -> "+opp.getName()+" via "+how);
          } }
        if(e.phase()==forge.game.phase.PhaseType.END_OF_TURN && game.getNextPlayerAfter(ph.getPlayerTurn())==me){
          for(var c:new ArrayList<>(me.getCardsIn(forge.game.zone.ZoneType.Battlefield))) if((c.getName().equals("Demonic Pact")||c.getName().equals("Kobayashi Maru Scenario")) && c.getController()==me && pactUp.getOrDefault(c.getId(),0)>=3){
            forge.game.card.Card gift=null; for(var h:me.getCardsIn(forge.game.zone.ZoneType.Hand)) if(h.getName().equals("Generous Gift")) gift=h;
            List<forge.game.card.Card> src=new ArrayList<>(); for(var l:me.getCardsIn(forge.game.zone.ZoneType.Battlefield)) if(l.isLand() && l.isUntapped()) src.add(l);
            if(gift!=null && src.size()>=3){ for(int i=0;i<3;i++) src.get(i).tap(true,null,me); game.getAction().moveToGraveyard(gift,null); game.getAction().destroy(c,null,false,null); exits[0]++; }
            else exits[1]++;
          } } } });
      final Map<String,Integer> outAt=new LinkedHashMap<>(); final int[] tick={0};
      game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void tb(forge.game.event.GameEventTurnBegan e){ tick[0]++;
          for(Player p:game.getRegisteredPlayers()) if(p.hasLost()) outAt.putIfAbsent(p.getName(),tick[0]); } });
      if(System.getProperty("dbg")!=null) game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void on(forge.game.event.GameEventTurnBegan e){ for(Player p:game.getPlayers()) if(p.getName().equals(System.getProperty("dbg")) && e.turnOwner().toString().contains(p.getName())) System.out.println("  DBG T"+e.turnNumber()+" life="+p.getLife()+" hand="+p.getCardsIn(forge.game.zone.ZoneType.Hand)+" bf="+p.getCardsIn(forge.game.zone.ZoneType.Battlefield)); } });
      /* decision points for decision tests (EXPERIMENTS.md, layer 2): -Dsisko.dumpStates=DIR writes the whole game state
         at the start of the tested deck's first main phase, from turn 3 on, with chance -Dsisko.dumpRate (default 0.2),
         as Forge game-state text plus a "# tested=pN" line naming the tested seat. */
      { final String dumpDir=System.getProperty("sisko.dumpStates"); final double rate=Double.parseDouble(System.getProperty("sisko.dumpRate","0.2"));
        final Random dr=new Random(seed*31L+g); final int gNo=g;
        if(dumpDir!=null) game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void dump(forge.game.event.GameEventTurnPhase e){
          try{ var ph=game.getPhaseHandler(); Player pt=ph.getPlayerTurn();
            if(ph.getPhase()!=forge.game.phase.PhaseType.MAIN1 || pt==null || !trackedNames.contains(pt.getName()) || ph.getTurn()<=2*game.getPlayers().size() || dr.nextDouble()>=rate) return;
            GameState gs=new GameState(); gs.initFromGame(game);
            String head="# tested=p"+game.getPlayers().indexOf(pt)+"\n# deck="+pt.getName()+"\n# seed="+seed+" game="+gNo+" turn="+ph.getTurn()+"\n# players="+game.getPlayers().size()+"\n";
            new File(dumpDir).mkdirs();
            java.nio.file.Files.writeString(java.nio.file.Paths.get(dumpDir, pt.getName()+"_"+seed+"_"+gNo+"_"+ph.getTurn()+".state"), head+gs);
          }catch(Throwable x){ System.err.println("dumpStates: "+x); } } }); }
      long s=System.currentTimeMillis(); String res2;
      ExecutorService ex=Executors.newSingleThreadExecutor(); Future<?> f=ex.submit(()->mc.startGame(game));
      // slow games: a board summary at 3 and 7.5 minutes and at the cut ("SLOW" lines, diagnostics only)
      final long w0=System.currentTimeMillis();
      /* GSTAT (Dec 26, 2026): per game, the largest board seen at any turn start (all permanents / creatures across every
         seat) and the most items on the stack, so the lab can see how much runner time goes to huge boards. */
      final int[] gmax={0,0,0};
      game.subscribeToEvents(new Object(){ @com.google.common.eventbus.Subscribe public void gstat(forge.game.event.GameEventTurnBegan e){
        int perm=0, crt=0; for(Player p:game.getPlayers()){ perm+=p.getCardsIn(forge.game.zone.ZoneType.Battlefield).size(); crt+=p.getCreaturesInPlay().size(); }
        gmax[0]=Math.max(gmax[0],perm); gmax[1]=Math.max(gmax[1],crt); }
        @com.google.common.eventbus.Subscribe public void gstack(forge.game.event.GameEventSpellAbilityCast e){ gmax[2]=Math.max(gmax[2],game.getStack().size()); } });
      for(long chk: new long[]{180,450}){ if(chk>=timeout) break; long left=chk*1000-(System.currentTimeMillis()-w0); if(left<=0) continue;
        try{ f.get(left,TimeUnit.MILLISECONDS); break; }catch(TimeoutException te0){ System.out.println(slowLine(game,chk)); }catch(Exception e0){ crashed[0]=e0; break; } }
      try { if(!f.isDone()) f.get(Math.max(1,timeout*1000-(System.currentTimeMillis()-w0)),TimeUnit.MILLISECONDS); } catch(TimeoutException te){ System.out.println(slowLine(game,timeout)); cut[0]=true; try{ game.setGameOver(forge.game.GameEndReason.Draw);}catch(Throwable x){} f.cancel(true); try{ f.get(20,TimeUnit.SECONDS);}catch(Throwable x){} } catch(Exception e){ e.printStackTrace(); }
      ex.shutdownNow();
      int turn=game.getPhaseHandler().getTurn();
      if(game.getOutcome()==null || game.getOutcome().isDraw()) res2="Draw"; else res2=game.getOutcome().getWinningLobbyPlayer().getName();
      if(!game.isGameOver() || cut[0]) res2="Draw";   // cut off (round cap or time limit): nobody won; Forge would otherwise name an arbitrary winner
      if(Boolean.getBoolean("sisko.stateLog")) System.out.println("WINNER\t"+res2);
      // a game thread that died with an exception left the game unfinished: it used to be scored as a silent "Draw"
      // (Dec 17, 2026: about one game in five in some game logs). Now it says so, with where it died.
      if(crashed[0]!=null && !game.isGameOver()){ Throwable c=crashed[0].getCause()!=null?crashed[0].getCause():crashed[0];
        StringBuilder cs=new StringBuilder("CRASH\tturn="+game.getPhaseHandler().getTurn()+"\t"+c); int k2=0;
        for(StackTraceElement el:c.getStackTrace()){ if(k2++>=12) break; cs.append("\t").append(el.getClassName().replace("forge.","")).append(".").append(el.getMethodName()).append(":").append(el.getLineNumber()); }
        System.out.println(cs); res2="Crash"; }
      if(trackedOut[0]) res2="TrackedOut";   // ended early once the tracked deck was eliminated (a loss for it)
      wins.merge(res2,1,Integer::sum);
      StringBuilder life=new StringBuilder(); for(Player p:game.getRegisteredPlayers()) life.append(p.getName().replaceAll(" .*","")).append("=").append(p.getLife()).append(p.hasLost()?"x ":" ");
      if(!use.isEmpty()){ StringBuilder ub=new StringBuilder("USE"); for(var en:use.entrySet()){ int[] r=en.getValue(); ub.append("\t").append(en.getKey()).append("~").append(r[0]).append("~").append(r[1]).append("~").append(r[2]).append("~").append(r[3]).append("~").append(r[4]); } System.out.println(ub); }
      if(!keptHand.isEmpty()){ System.out.println("HAND\t"+String.join("\t",keptHand)); }
      if(!libOrder.isEmpty()){ System.out.println("LIB\t"+String.join("\t",libOrder)); }
      if(!dealOrder.isEmpty()){ System.out.println("DEAL\t"+String.join("\t",dealOrder)); }
      try { forge.ai.AiCache.clear(); } catch(Throwable x){ }   // Dec 29, 2026: a shared AI cache kept the last game's copies alive into the next game
      // MEM (Dec 29, 2026): memory left after a full GC once the game is over (-Dsisko.memDiag=true), and the top classes
      // on the heap when it stays high: finds what keeps old games alive after one runs out of memory.
      if(Boolean.getBoolean("sisko.memDiag")){ try { System.gc(); Runtime rt=Runtime.getRuntime(); long used=(rt.totalMemory()-rt.freeMemory())>>20;
        System.out.println("MEM\tgame="+g+"\tusedAfterGC="+used+"MB\tthreads="+Thread.activeCount());
        if(used>Integer.getInteger("sisko.memDiagMB",800)){ Process pr=new ProcessBuilder("jcmd",String.valueOf(ProcessHandle.current().pid()),"GC.class_histogram").redirectErrorStream(true).start();
          try(var br=new java.io.BufferedReader(new java.io.InputStreamReader(pr.getInputStream()))){ String ln; int hk=0; while((ln=br.readLine())!=null && hk++<45) System.out.println("HISTO\t"+ln.trim()); }
          for(Thread t:Thread.getAllStackTraces().keySet()) if(t.isAlive() && t!=Thread.currentThread()) System.out.println("THREAD\t"+t.getName()+"\t"+t.getState()+"\tdaemon="+t.isDaemon());
          String dp=System.getProperty("sisko.memDump"); if(dp!=null && !new java.io.File(dp).exists()){   // one heap dump for leak analysis (replay.yml runs Eclipse MAT on it)
            Process pd=new ProcessBuilder("jcmd",String.valueOf(ProcessHandle.current().pid()),"GC.heap_dump",dp).redirectErrorStream(true).start(); pd.waitFor(); System.out.println("MEM\theap dump written to "+dp); } }
      } catch(Throwable x){ System.out.println("MEM\terror\t"+x); } }
      if(PASSES==2 && pass==0){ LAST_SEEN.clear(); LAST_SEEN.addAll(seenA.keySet()); }
      if(!seenA.isEmpty()){ StringBuilder sb=new StringBuilder("SEEN"); for(var en:seenA.entrySet()) sb.append("\t").append(en.getKey()).append("~").append(en.getValue()); System.out.println(sb); }
      for(var pe2:handP.entrySet()) System.out.println("HANDP\t"+pe2.getKey()+(pe2.getValue().isEmpty()?"":"\t"+String.join("\t",pe2.getValue())));
      for(var pe2:dealP.entrySet()) if(!pe2.getValue().isEmpty()) System.out.println("DEALP\t"+pe2.getKey()+"\t"+String.join("\t",pe2.getValue()));
      for(var pe2:seenP.entrySet()){ StringBuilder sb=new StringBuilder("SEENP\t").append(pe2.getKey()); for(var en:pe2.getValue().entrySet()) sb.append("\t").append(en.getKey()).append("~").append(en.getValue()); System.out.println(sb); }
      for(var be:burnP.entrySet()) System.out.println("BURN\t"+be.getKey()+"\t"+be.getValue());
      if(Boolean.getBoolean("sisko.debugInstants") && auditDeck!=null) for(Player p:game.getRegisteredPlayers()) if(p.getName().equals(auditDeck)){
        StringBuilder hb=new StringBuilder(); for(var hc:p.getCardsIn(forge.game.zone.ZoneType.Hand)) if(hc.isInstant()) hb.append(hc.getName()).append(";");
        System.out.println("ENDHAND\t"+auditDeck+"\t"+(p.hasLost()?"lost":"alive")+"\t"+p.getCardsIn(forge.game.zone.ZoneType.Hand).size()+"\t"+hb); }
      for(var ce:cmdrP.entrySet()) System.out.println("CMDR\t"+ce.getKey()+"\t"+ce.getValue()[0]+"\t"+ce.getValue()[1]+"\t"+ce.getValue()[2]);
      for(String pl:seenP.keySet()){ var um=usedP.getOrDefault(pl,Map.of()); var am=actsP.getOrDefault(pl,Map.of()); if(um.isEmpty() && am.isEmpty()) continue;
        java.util.Set<String> ks=new java.util.LinkedHashSet<>(um.keySet()); ks.addAll(am.keySet());
        StringBuilder sb=new StringBuilder("USEP\t").append(pl);
        for(String ck:ks) sb.append("\t").append(ck).append("~").append(um.containsKey(ck)?String.valueOf(um.get(ck)):"-").append("~").append(am.getOrDefault(ck,0));
        System.out.println(sb); }
      System.out.println("POD "+pod.stream().map(Deck::getName).toList()); System.out.printf("G%d winner=%s turn=%d (round %.1f) %dms  %s%n", g+1, res2, turn, turn/(double)k, System.currentTimeMillis()-s, life); System.out.println("GSTAT\t"+(g+1)+"\t"+(System.currentTimeMillis()-s)+"\t"+gmax[0]+"\t"+gmax[1]+"\t"+gmax[2]);
      { int T=tick[0]+1; for(Player p:game.getRegisteredPlayers()) if(p.hasLost()) outAt.putIfAbsent(p.getName(),T);
        StringBuilder sb=new StringBuilder("PLACE "); for(Player p:game.getRegisteredPlayers()){ Integer o=outAt.get(p.getName()); sb.append(p.getName()).append(":").append(o==null?"alive":o).append(":").append(p.getLife()).append(" "); } System.out.println(sb); }
      if(auditDeck!=null && Boolean.getBoolean("sisko.deathLog")) for(Player p:game.getRegisteredPlayers()) if(p.getName().equals(auditDeck) && p.hasLost()){
        Map<String,Integer> agg=new TreeMap<>(); for(String[] h:hits) if(Integer.parseInt(h[0])>=lifeAtRound[1]) agg.merge(h[1]+" ("+h[2]+", "+h[4]+")",Integer.parseInt(h[3]),Integer::sum);
        String why=p.getOutcome()==null?"?":String.valueOf(p.getOutcome().lossState);
        System.out.println("DEATH\t"+auditDeck+"\tturn="+game.getPhaseHandler().getTurn()+"\treason="+why+"\tlifeAtOwnTurn="+lifeAtRound[0]+"\tround="+agg); }
      System.out.println("OFF "+offs); if(dmgHook[0]!=null) dmgHook[0].run(); if(strat!=null) System.out.println("STRAT band="+band[0]+" pos="+pos[0]); if(pe!=null) System.out.println("PACTEXIT ok="+exits[0]+" fail="+exits[1]); System.out.println("DIL "+dil+" GROSS "+gross[0]); { StringBuilder sb=new StringBuilder("SEEN "); for(var en:seen.entrySet()) sb.append(en.getKey()).append("@").append(en.getValue()).append(";"); System.out.println(sb); }
      /* lookahead health after every game (cumulative for this process): decisions, decided by rollouts, rollouts, failures */
      try{ String st=forge.ai.simulation.FlatMonteCarloStats.summary(); int nl=st.indexOf(10); System.out.println(Boolean.getBoolean("sisko.mcStatsFull")||nl<=0?st:st.substring(0,nl)); }catch(Throwable x){}
      if(log){ var L=game.getGameLog().getLogEntries(null); Collections.reverse(L); for(var l:L) System.out.println("  | "+l); }
      System.out.flush();
    }
    System.out.println("RESULT "+wins);
    System.exit(0);
  }
}
