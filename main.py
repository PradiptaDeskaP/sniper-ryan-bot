# MAIN.py

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import os
import time
import sys
from telegram_bot import load_sent_alerts, save_sent_alert, send_telegram_message
import json  
import math

ANALYSIS_CACHE_DIR = "analysis_cache"
IHSG_STOCKS = [
    # Banking
    'BBCA.JK', 'BBRI.JK', 'BMRI.JK', 'BBNI.JK', 'ARTO.JK', 'BNGA.JK', 'BBTN.JK', 'BRIS.JK',
    'BTPS.JK', 'BJTM.JK', 'AGRO.JK', 'BBKP.JK', 'BJBR.JK', 'NISP.JK', 'BBYB.JK', 'BDMN.JK',
    'BBHI.JK', 'BABP.JK', 'BANK.JK', 'BNLI.JK', 'PNBS.JK', 'INPC.JK', 'BNII.JK', 'PNBN.JK',
    'BTPN.JK', 'BGTG.JK', 'BSWD.JK', 'MASB.JK', 'BBMD.JK', 'BBSI.JK', 'SDRA.JK', 'BMAS.JK',
    'BCIC.JK', 'BINA.JK', 'AGRS.JK', 'BKSW.JK', 'DNAR.JK', 'MCOR.JK', 'BVIC.JK', 'AMAR.JK',
    'BSIM.JK', 'NOBU.JK', 'MAYA.JK', 'BEKS.JK', 'MEGA.JK', 'BACA.JK', 'BNBA.JK',
    # Consumer Goods
    'UNVR.JK', 'INDF.JK', 'ICBP.JK', 'KLBF.JK', 'ACES.JK', 'AKKU.JK', 'ARGO.JK', 'ARTA.JK',
    'AUTO.JK', 'BATA.JK', 'BAYU.JK', 'BIMA.JK', 'BLTZ.JK', 'BMTR.JK', 'BOLT.JK', 'BRAM.JK',
    'BUVA.JK', 'CINT.JK', 'CNTX.JK', 'CSAP.JK', 'ECII.JK', 'ERAA.JK', 'ERTX.JK', 'ESTI.JK',
    'FAST.JK', 'FORU.JK', 'GDYR.JK', 'GEMA.JK', 'GJTL.JK', 'GLOB.JK', 'GWSA.JK', 'HOME.JK',
    'HOTL.JK', 'IIKP.JK', 'IMAS.JK', 'INDR.JK', 'INDS.JK', 'JIHD.JK', 'JSPT.JK', 'KICI.JK',
    'KPIG.JK', 'LMPI.JK', 'LPIN.JK', 'LPPF.JK', 'MAPI.JK', 'MASA.JK', 'MDIA.JK', 'MGNA.JK',
    'MICE.JK', 'MNCN.JK', 'MPMX.JK', 'MSKY.JK', 'MYTX.JK', 'PANR.JK', 'PBRX.JK', 'PDES.JK',
    'PGLI.JK', 'PJAA.JK', 'PNSE.JK', 'POLY.JK', 'PSKT.JK', 'PTSP.JK', 'RALS.JK', 'RICY.JK',
    'SCMA.JK', 'SHID.JK', 'SMSM.JK', 'SONA.JK', 'SRIL.JK', 'SSTM.JK', 'TELE.JK', 'TFCO.JK',
    'TMPO.JK', 'TRIO.JK', 'TRIS.JK', 'UNIT.JK', 'VIVA.JK', 'JGLE.JK', 'MARI.JK', 'MKNT.JK',
    'BOGA.JK', 'CARS.JK', 'MINA.JK', 'MAPB.JK', 'WOOD.JK', 'HRTA.JK', 'MABA.JK', 'BELL.JK',
    'DFAM.JK', 'PZZA.JK', 'MSIN.JK', 'MAPA.JK', 'NUSA.JK', 'FILM.JK', 'DIGI.JK', 'DUCK.JK',
    'YELO.JK', 'SOTS.JK', 'ZONE.JK', 'CLAY.JK', 'NATO.JK', 'HRME.JK', 'FITT.JK', 'BOLA.JK',
    'POLU.JK', 'IPTV.JK', 'EAST.JK', 'KOTA.JK', 'INOV.JK', 'SLIS.JK', 'PMJS.JK', 'SBAT.JK',
    'CBMF.JK', 'CSMI.JK', 'SOFA.JK', 'TOYS.JK', 'SCNP.JK', 'PLAN.JK', 'UFOE.JK', 'SNLK.JK',
    'LFLO.JK', 'LUCY.JK', 'MGLV.JK', 'IDEA.JK', 'DEPO.JK', 'DRMA.JK', 'ASLC.JK', 'NETV.JK',
    'BAUT.JK', 'ENAK.JK', 'BIKE.JK', 'SWID.JK', 'RAFI.JK', 'IMAS.JK', 'KLIN.JK', 'TOOL.JK',
    'KDTN.JK', 'ZATA.JK', 'ISAP.JK', 'BMBL.JK', 'FUTR.JK', 'HAJJ.JK', 'RAAM.JK', 'DOOH.JK',
    'TYRE.JK', 'VKTR.JK', 'CNMA.JK', 'ERAL.JK', 'LMAX.JK', 'BABY.JK', 'AEGS.JK', 'GRPH.JK',
    'ACRO.JK', 'UNTD.JK', 'MEJA.JK', 'LIVE.JK', 'BAIK.JK', 'SPRE.JK', 'PART.JK', 'GOLF.JK',
    'DOSS.JK', 'VERN.JK', 'MDIY.JK', 'MERI.JK', 'PMUI.JK', 'KAQI.JK', 'ESTA.JK',
    # Telekomunikasi & Infrastruktur
    'TLKM.JK', 'EXCL.JK', 'JSMR.JK', 'ATIC.JK', 'EMTK.JK', 'KREN.JK', 'LMAS.JK', 'MLPT.JK',
    'MTDL.JK', 'PTSN.JK', 'SKYB.JK', 'KIOS.JK', 'MCAS.JK', 'NFCX.JK', 'DIVA.JK', 'LUCK.JK',
    'ENVY.JK', 'HDIT.JK', 'TFAS.JK', 'DMMX.JK', 'GLVA.JK', 'PGJO.JK', 'CASH.JK', 'TECH.JK',
    'WIFI.JK', 'DCII.JK', 'EDGE.JK', 'ZYRX.JK', 'UVCR.JK', 'BUKA.JK', 'RUNS.JK', 'WGSH.JK',
    'WIRG.JK', 'GOTO.JK', 'AXIO.JK', 'BELI.JK', 'NINE.JK', 'ELIT.JK', 'IRSX.JK', 'CHIP.JK',
    'TRON.JK', 'MENN.JK', 'AWAN.JK', 'JATI.JK', 'CYBR.JK', 'IOTF.JK', 'MSTI.JK', 'TOSK.JK',
    'MPIX.JK', 'AREA.JK',
    # Transportasi & Logistik
    'AKSI.JK', 'ASSA.JK', 'BIRD.JK', 'BLTA.JK', 'CMPP.JK', 'GIAA.JK', 'IMJS.JK', 'LRNA.JK',
    'MIRA.JK', 'MITI.JK', 'NELY.JK', 'SAFE.JK', 'SDMU.JK', 'SMDR.JK', 'TAXI.JK', 'TMAS.JK',
    'WEHA.JK', 'HELI.JK', 'TRUK.JK', 'TNCA.JK', 'IMAS.JK', 'SAPX.JK', 'DEAL.JK', 'JAYA.JK',
    'KJEN.JK', 'PURA.JK', 'PPGL.JK', 'TRJA.JK', 'HAIS.JK', 'HATM.JK', 'RCCC.JK', 'ELPI.JK',
    'LAJU.JK', 'GTRA.JK', 'MPXL.JK', 'KLAS.JK', 'LOPI.JK', 'BLOG.JK',
    # Financials
    'ABDA.JK', 'ADMF.JK', 'AHAP.JK', 'AMAG.JK', 'APIC.JK', 'ASBI.JK', 'ASDM.JK', 'ASJT.JK',
    'ASMI.JK', 'ASRM.JK', 'BFIN.JK', 'BPFI.JK', 'BPII.JK', 'CFIN.JK', 'DEFI.JK', 'DNET.JK',
    'GSMF.JK', 'HDFA.JK', 'LPGI.JK', 'LPPS.JK', 'MFIN.JK', 'MREI.JK', 'OCAP.JK', 'PADI.JK',
    'PALM.JK', 'PANS.JK', 'PEGE.JK', 'PLAS.JK', 'PNIN.JK', 'PNLF.JK', 'POOL.JK', 'RELI.JK',
    'SMMA.JK', 'SRTG.JK', 'STAR.JK', 'TIFA.JK', 'TRIM.JK', 'TRUS.JK', 'VICO.JK', 'VINS.JK',
    'VRNA.JK', 'WOMF.JK', 'YULE.JK', 'CASA.JK', 'MTWI.JK', 'JMAS.JK', 'NICK.JK', 'TUGU.JK',
    'POLA.JK', 'SFAN.JK', 'LIFE.JK', 'FUJI.JK', 'AMOR.JK', 'BHAT.JK', 'VTNY.JK', 'YOII.JK',
    'COIN.JK',
    # Basic Materials
    'ADMG.JK', 'AGII.JK', 'AKPI.JK', 'ALDO.JK', 'ALKA.JK', 'ALMI.JK', 'ANTM.JK', 'APLI.JK',
    'BAJA.JK', 'BMSR.JK', 'BRNA.JK', 'BRPT.JK', 'BTON.JK', 'CITA.JK', 'CLPI.JK', 'CTBN.JK',
    'DKFT.JK', 'DPNS.JK', 'EKAD.JK', 'ESSA.JK', 'ETWA.JK', 'FASW.JK', 'FPNI.JK', 'GDST.JK',
    'IGAR.JK', 'INAI.JK', 'INCI.JK', 'INCO.JK', 'INKP.JK', 'INRU.JK', 'INTD.JK', 'INTP.JK',
    'IPOL.JK', 'ISSP.JK', 'KBRI.JK', 'KDSI.JK', 'KRAS.JK', 'LMSH.JK', 'LTLS.JK', 'MDKA.JK',
    'NIKL.JK', 'OKAS.JK', 'PICO.JK', 'PSAB.JK', 'SIMA.JK', 'SMBR.JK', 'SMCB.JK', 'SMGR.JK',
    'SPMA.JK', 'SQMI.JK', 'SRSN.JK', 'SULI.JK', 'TALF.JK', 'TBMS.JK', 'TINS.JK', 'TIRT.JK',
    'TKIM.JK', 'TPIA.JK', 'TRST.JK', 'UNIC.JK', 'WTON.JK', 'YPAS.JK', 'INCF.JK', 'WSBP.JK',
    'KMTR.JK', 'MDKI.JK', 'ZINC.JK', 'PBID.JK', 'TDPM.JK', 'SWAT.JK', 'MOLI.JK', 'HKMU.JK',
    'KAYU.JK', 'SMKL.JK', 'GGRP.JK', 'OPMS.JK', 'PURE.JK', 'ESIP.JK', 'IFSH.JK', 'IFII.JK',
    'SAMF.JK', 'EPAC.JK', 'BEBS.JK', 'NPGF.JK', 'ARCI.JK', 'NICL.JK', 'SBMA.JK', 'CMNT.JK',
    'OBMD.JK', 'AVIA.JK', 'CHEM.JK', 'KKES.JK', 'PDPP.JK', 'FWCT.JK', 'PACK.JK', 'NCKL.JK',
    'MBMA.JK', 'AMMN.JK', 'PPRI.JK', 'NICE.JK', 'SMLE.JK', 'SMGA.JK', 'SOLA.JK', 'BATR.JK',
    'BLES.JK', 'PTMR.JK', 'DAAZ.JK', 'DGWG.JK', 'MINE.JK', 'ASPR.JK', 'AYLS.JK', 'BRMS.JK',
    # Healthcare
    'DVLA.JK', 'INAF.JK', 'KAEF.JK', 'MERK.JK', 'MIKA.JK', 'PYFA.JK', 'SAME.JK', 'SIDO.JK',
    'SCPI.JK', 'SILO.JK', 'SRAJ.JK', 'TSPC.JK', 'PRDA.JK', 'PRIM.JK', 'PEHA.JK', 'HEAL.JK',
    'IRRA.JK', 'SOHO.JK', 'DGNS.JK', 'BMHS.JK', 'RSGK.JK', 'MTMH.JK', 'MEDS.JK', 'PRAY.JK',
    'OMED.JK', 'MMIX.JK', 'PEVE.JK', 'HALO.JK', 'RSCH.JK', 'IKPM.JK', 'SURI.JK', 'LABS.JK',
    'OBAT.JK', 'CHEK.JK', 'MDLA.JK', 'DKHA.JK', 'CARE.JK',
    # Non-Cyclical
    'AALI.JK', 'ADES.JK', 'AISA.JK', 'ALTO.JK', 'AMRT.JK', 'ANJT.JK', 'BISI.JK', 'BTEK.JK',
    'BUDI.JK', 'BWPT.JK', 'CEKA.JK', 'CPIN.JK', 'CPRO.JK', 'DLTA.JK', 'DSFI.JK', 'DSNG.JK',
    'EPMT.JK', 'FISH.JK', 'GGRM.JK', 'GOLL.JK', 'GZCO.JK', 'HERO.JK', 'HMSP.JK', 'JAWA.JK',
    'JPFA.JK', 'LAPD.JK', 'LSIP.JK', 'MAGP.JK', 'MAIN.JK', 'MBTO.JK', 'MIDI.JK', 'MLBI.JK',
    'MLPL.JK', 'MPPA.JK', 'MRAT.JK', 'PSDN.JK', 'RANC.JK', 'ROTI.JK', 'SDPC.JK', 'SGRO.JK',
    'SIMP.JK', 'SIPD.JK', 'SKBM.JK', 'SKLT.JK', 'SMAR.JK', 'SSMS.JK', 'STTP.JK', 'TBLA.JK',
    'TGKA.JK', 'ULTJ.JK', 'UNSP.JK', 'WAPO.JK', 'WICO.JK', 'WIIM.JK', 'DAYA.JK', 'DPUM.JK',
    'KINO.JK', 'CLEO.JK', 'HOKI.JK', 'CAMP.JK', 'PCAR.JK', 'MGRO.JK', 'ANDI.JK', 'GOOD.JK',
    'FOOD.JK', 'BEEF.JK', 'COCO.JK', 'ITIC.JK', 'KEJU.JK', 'PSGO.JK', 'AGAR.JK', 'UGID.JK',
    'CSRA.JK', 'DMND.JK', 'IKAN.JK', 'PGUN.JK', 'PNGO.JK', 'KMDS.JK', 'VICI.JK', 'PMMP.JK',
    'FAPA.JK', 'WMUU.JK', 'TAPG.JK', 'FLMC.JK', 'OILS.JK', 'BOBA.JK', 'CMRY.JK', 'TAYS.JK',
    'WMPP.JK', 'IPPE.JK', 'NASI.JK', 'STAA.JK', 'NANO.JK', 'TLDN.JK', 'IBOS.JK', 'ASHA.JK',
    'TRGU.JK', 'DEWI.JK', 'GULA.JK', 'JARR.JK', 'AMMS.JK', 'EURO.JK', 'BUAH.JK', 'CRAB.JK',
    'CBUT.JK', 'MKTR.JK', 'SOUL.JK', 'BEER.JK', 'WINE.JK', 'NAYZ.JK', 'NSSS.JK', 'MAXI.JK',
    'GRPM.JK', 'TGUK.JK', 'PTPS.JK', 'STRK.JK', 'UDNG.JK', 'AYAM.JK', 'MSJA.JK', 'ISEA.JK',
    'GUNA.JK', 'NEST.JK', 'BRRC.JK', 'YUPI.JK', 'FORE.JK',
    # Industrial
    'AMFG.JK', 'AMIN.JK', 'APII.JK', 'ARNA.JK', 'ASGR.JK', 'ASII.JK', 'BHIT.JK', 'BNBR.JK',
    'CTTH.JK', 'DYAN.JK', 'HEXA.JK', 'IBFN.JK', 'ICON.JK', 'IKAI.JK', 'IKBI.JK', 'IMPC.JK',
    'INDX.JK', 'INTA.JK', 'JECC.JK', 'JTPE.JK', 'KBLI.JK', 'KBLM.JK', 'KIAS.JK', 'KOIN.JK',
    'KOBX.JK', 'KONI.JK', 'MDRN.JK', 'LION.JK', 'MFMI.JK', 'MLIA.JK', 'SCCO.JK', 'TIRA.JK',
    'TOTO.JK', 'TRIL.JK', 'UNTR.JK', 'VOKS.JK', 'ZBRA.JK', 'MARK.JK', 'SKRN.JK', 'SPTO.JK',
    'CAKK.JK', 'SOSS.JK', 'CCSI.JK', 'BLUE.JK', 'ARKA.JK', 'SINI.JK', 'HOPE.JK', 'LABA.JK',
    'GPSO.JK', 'KUAS.JK', 'BINO.JK', 'NTBK.JK', 'PADA.JK', 'KING.JK', 'PTMP.JK', 'PIPA.JK',
    'SMIL.JK', 'CRSN.JK', 'WIDI.JK', 'FOLK.JK', 'MUTU.JK', 'HYGN.JK', 'VISI.JK', 'MHKI.JK',
    # Energy & Mining
    'PGAS.JK', 'ADRO.JK', 'PTBA.JK', 'APEX.JK', 'NAIK.JK', 'ABMM.JK', 'AIMS.JK', 'AKRA.JK',
    'ARII.JK', 'ARTI.JK', 'BBRM.JK', 'BIPI.JK', 'BSSR.JK', 'BURR.JK', 'BULL.JK', 'BUMI.JK',
    'BYAN.JK', 'CANI.JK', 'CNKO.JK', 'DEWA.JK', 'DOID.JK', 'DSSA.JK', 'ELSA.JK', 'ENRG.JK',
    'GEMS.JK', 'GTBO.JK', 'HITS.JK', 'HRUM.JK', 'IATA.JK', 'INDY.JK', 'ITMA.JK', 'ITMG.JK',
    'KKGI.JK', 'KOPI.JK', 'LEAD.JK', 'MBAP.JK', 'MBSS.JK', 'MEDC.JK', 'MTFN.JK', 'MYOH.JK',
    'PKPK.JK', 'PTIS.JK', 'PTRO.JK', 'RAJA.JK', 'RIGS.JK', 'RUIS.JK', 'SMMT.JK', 'SMRU.JK',
    'SOCI.JK', 'SUGI.JK', 'TPMA.JK', 'TRAM.JK', 'WINS.JK', 'SHIP.JK', 'TAMU.JK', 'FIRE.JK',
    'PSSI.JK', 'DWGL.JK', 'BOSS.JK', 'JSKY.JK', 'INPS.JK', 'TCPI.JK', 'SURE.JK', 'WOWS.JK',
    'TEBE.JK', 'SGER.JK', 'UNIQ.JK', 'MCOL.JK', 'GTSI.JK', 'RMKE.JK', 'BSML.JK', 'ADMR.JK',
    'SEMA.JK', 'SICO.JK', 'COAL.JK', 'SUNI.JK', 'CBRE.JK', 'HILL.JK', 'CUAN.JK', 'MAHA.JK',
    'RMKO.JK', 'HUMI.JK', 'RGAS.JK', 'CGAS.JK', 'ALII.JK', 'MKAP.JK', 'ATLA.JK', 'BOAT.JK',
    'AADI.JK', 'RATU.JK', 'PSAT.JK', 'CDIA.JK', 'BESS.JK',
    # Infrastruktur
    'ACST.JK', 'ADHI.JK', 'BALI.JK', 'BTEL.JK', 'BUKK.JK', 'CASS.JK', 'CENT.JK', 'CMNP.JK',
    'DGIK.JK', 'GOLD.JK', 'HADE.JK', 'IBST.JK', 'JKON.JK', 'KARW.JK', 'KBLV.JK', 'LINK.JK',
    'NRCA.JK', 'PTPP.JK', 'SSIA.JK', 'SUPR.JK', 'TBIG.JK', 'TOTL.JK', 'TOWR.JK', 'WIKA.JK',
    'IDPR.JK', 'MTRA.JK', 'OASA.JK', 'POWR.JK', 'PBSA.JK', 'PORT.JK', 'TGRA.JK', 'TOPS.JK',
    'MPOW.JK', 'GMFI.JK', 'PPRE.JK', 'WEGE.JK', 'MORA.JK', 'IPCM.JK', 'LCKM.JK', 'GHON.JK',
    'IPCC.JK', 'MTPS.JK', 'JAST.JK', 'KEEN.JK', 'PTPW.JK', 'TAMA.JK', 'RONY.JK', 'PTDU.JK',
    'KETR.JK', 'FIMP.JK', 'MTEL.JK', 'SMKM.JK', 'ARKO.JK', 'KRYA.JK', 'PGEO.JK', 'BDKR.JK',
    'INET.JK', 'BREN.JK', 'KOKA.JK', 'ASLI.JK', 'MANG.JK', 'DATA.JK', 'HGII.JK',
    # Properti & Real Estate
    'BSDE.JK', 'LPKR.JK', 'WSKT.JK', 'APLN.JK', 'ASRI.JK', 'BAPA.JK', 'BEST.JK', 'BIKA.JK',
    'BIPP.JK', 'BKDP.JK', 'BKSL.JK', 'COWL.JK', 'CTRA.JK', 'DART.JK', 'DILD.JK', 'DMAS.JK',
    'DUTI.JK', 'ELTY.JK', 'BMDE.JK', 'FMII.JK', 'GAMA.JK', 'GMTD.JK', 'GPRA.JK', 'INPP.JK',
    'KIJA.JK', 'JPRT.JK', 'LCGP.JK', 'LPCK.JK', 'LPLI.JK', 'MDLN.JK', 'MKPI.JK', 'MMLP.JK',
    'MTSM.JK', 'MTLA.JK', 'NIRO.JK', 'OMRE.JK', 'PLIN.JK', 'PPRO.JK', 'PUDP.JK', 'PWON.JK',
    'RBMS.JK', 'RDTX.JK', 'RIMO.JK', 'RODA.JK', 'SMDM.JK', 'SMRA.JK', 'TARA.JK', 'CSIS.JK',
    'ARMY.JK', 'NASA.JK', 'RISE.JK', 'POLL.JK', 'LAND.JK', 'PANI.JK', 'CITY.JK', 'MPRO.JK',
    'SATU.JK', 'URBN.JK', 'POLI.JK', 'CPRI.JK', 'POSA.JK', 'PAMG.JK', 'BAPI.JK', 'NZIA.JK',
    'REAL.JK', 'INDO.JK', 'TRIN.JK', 'KBAG.JK', 'BBSS.JK', 'UANG.JK', 'PURI.JK', 'HOMI.JK',
    'ROCK.JK', 'ATAP.JK', 'ADCP.JK', 'TRUE.JK', 'IPAC.JK', 'WINR.JK', 'BSBK.JK', 'CBPE.JK',
    'VAST.JK', 'SAGE.JK', 'RELF.JK', 'HBAT.JK', 'GRIA.JK', 'MSIE.JK', 'KOCI.JK', 'KSIX.JK',
    'CBDK.JK', 'DADA.JK', 'ASPI.JK', 'AMAN.JK'
]

SNP500_STOCKS = [
    'NVDA', 'AAPL', 'MSFT', 'AMZN', 'GOOGL', 'AVGO', 'GOOG', 'META', 'TSLA', 'BRK.B',
    'JPM', 'WMT', 'LLY', 'ORCL', 'V', 'MA', 'XOM', 'PLTR', 'NFLX', 'JNJ',
    'AMD', 'COST', 'BAC', 'ABBV', 'HD', 'PG', 'GE', 'CVX', 'UNH', 'KO',
    'CSCO', 'IBM', 'WFC', 'CAT', 'MS', 'MU', 'AXP', 'CRM', 'GS', 'RTX',
    'TMUS', 'PM', 'APP', 'ABT', 'MRK', 'TMO', 'MCD', 'DIS', 'UBER', 'PEP',
    'ANET', 'LRCX', 'LIN', 'QCOM', 'NOW', 'INTC', 'ISRG', 'INTU', 'AMAT', 'C',
    'T', 'SCHW', 'APH', 'NEE', 'BLK', 'VZ', 'BKNG', 'AMGN', 'KLAC', 'GEV',
    'TJX', 'ACN', 'BA', 'DHR', 'BSX', 'PANW', 'GILD', 'ETN', 'SPGI',
    'TXN', 'ADBE', 'PFE', 'COF', 'CRWD', 'SYK', 'LOW', 'UNP', 'HOOD', 'HON',
    'DE', 'WELL', 'PGR', 'CEG', 'MDT', 'PLD', 'ADI', 'BX', 'LMT', 'COP',
    'VRTX', 'CB', 'DASH', 'DELL', 'HCA', 'KKR', 'ADP', 'SO', 'CMCSA', 'MCK',
    'TT', 'CVS', 'PH', 'DUK', 'CME', 'NKE', 'MO', 'BMY', 'GD', 'CDNS',
    'SBUX', 'MMM', 'NEM', 'COIN', 'MMC', 'MCO', 'SHW', 'SNPS', 'AMT', 'ICE',
    'NOC', 'EQIX', 'HWM', 'UPS', 'WM', 'ORLY', 'EMR', 'RCL', 'ABNB', 'BK',
    'JCI', 'MDLZ', 'TDG', 'CTAS', 'AON', 'TEL', 'ECL', 'USB', 'GLW', 'PNC',
    'APO', 'ITW', 'MAR', 'WMB', 'ELV', 'REGN', 'MSI', 'CSX', 'PWR', 'FTNT',
    'COR', 'CI', 'MNST', 'RSG', 'PYPL', 'GM', 'AEP', 'ADSK', 'WDAY', 'AJG',
    'ZTS', 'VST', 'NSC', 'CL', 'AZO', 'CMI', 'SRE', 'TRV', 'FDX', 'FCX',
    'HLT', 'MPC', 'DLR', 'KMI', 'EOG', 'AXON', 'SPG', 'AFL', 'TFC', 'DDOG', 'WBD',
    'URI', 'PSX', 'STX', 'LHX', 'APD', 'SLB', 'MET', 'O', 'NXPI', 'F',
    'VLO', 'ROST', 'PCAR', 'WDC', 'BDX', 'ALL', 'IDXX', 'CARR', 'D', 'EA',
    'PSA', 'NDAQ', 'EW', 'MPWR', 'ROP', 'XEL', 'BKR', 'TTWO', 'FAST', 'GWW',
    'AME', 'EXC', 'XYZ', 'CBRE', 'CAH', 'MSCI', 'DHI', 'AIG', 'ETR', 'AMP',
    'KR', 'OKE', 'TGT', 'PAYX', 'CMG', 'CTVA', 'CPRT', 'A', 'FANG', 'ROK',
    'GRMN', 'OXY', 'PEG', 'LVS', 'FICO', 'KMB', 'CCI', 'YUM', 'VMC', 'CCL',
    'DAL', 'EBAY', 'MLM', 'KDP', 'IQV', 'XYL', 'PRU', 'OTIS', 'WEC', 'FI',
    'RMD', 'SYY', 'CTSH', 'ED', 'PCG', 'WAB', 'EL', 'HIG', 'LYV', 'VTR',
    'NUE', 'HSY', 'DD', 'GEHC', 'MCHP', 'HUM', 'EQT', 'NRG', 'TRGP', 'FIS',
    'STT', 'HPE', 'VICI', 'CHTR', 'ACGL', 'LEN', 'KEYS', 'RJF', 'IBKR', 'SMCI',
    'VRSK', 'UAL', 'IRM', 'IR', 'EME', 'WTW', 'ODFL', 'KHC', 'MTD', 'CSGP',
    'ADM', 'TER', 'K', 'TSCO', 'FSLR', 'EXR', 'MTB', 'DTE', 'ROL', 'AEE',
    'KVUE', 'ATO', 'FITB', 'ES', 'BRO', 'EXPE', 'WRB', 'PPL', 'SYF', 'FE',
    'HPQ', 'EFX', 'BR', 'CBOE', 'AWK', 'HUBB', 'CNP', 'DOV', 'GIS', 'AVB',
    'TDY', 'EXE', 'ETD', 'VLTO', 'LDOS', 'NTRS', 'CINF', 'PTC', 'WSM', 'JBL',
    'NTAP', 'PHM', 'ULTA', 'STE', 'STZ', 'STLD', 'DXCM', 'TPR', 'EQR', 'BIIB',
    'HAL', 'HBAN', 'TROW', 'VRSN', 'PODD', 'CMS', 'CFG', 'PPG', 'DG', 'TPL',
    'RF', 'CHD', 'EIX', 'LH', 'DRI', 'CDW', 'WAT', 'L', 'DVN', 'TYL',
    'SBAC', 'ON', 'IP', 'WST', 'LULU', 'DLTR', 'NI', 'ZBH', 'NVR', 'KEY','DGX', 'RL', 'SW', 'TRMB', 'BG', 'GPN', 'IT', 'J', 'PFG', 'GDDY',
    'CPAY', 'INCY', 'TSN', 'AMCR', 'CHRW', 'CTRA', 'LII', 'GPC', 'EVRG', 'APTV',
    'PKG', 'SNA', 'PNR', 'CNC', 'BBY', 'INVH', 'MKC', 'LNT', 'DOW', 'PSKY',
    'WY', 'EXPD', 'HOLX', 'GEN', 'ESS', 'IFF', 'JBHT', 'FTV', 'LUV', 'TKO',
    'ERIE', 'MAA', 'LYB', 'FFIV', 'OMC', 'ALLE', 'TXT', 'KIM', 'COO', 'UHS',
    'FOX', 'CLX', 'ZBRA', 'FOXA', 'AVY', 'CF', 'DPZ', 'MAS', 'EG', 'NDSN',
    'BF.B', 'BLDR', 'IEX', 'BALL', 'HII', 'REG', 'DOC', 'WYNN', 'DECK', 'SOLV',
    'VTRS', 'HRL', 'BEN', 'ALB', 'SWKS', 'BXP', 'UDR', 'SJM', 'HST', 'DAY',
    'RVTY', 'JKHY', 'AKAM', 'HAS', 'AIZ', 'GL', 'CPT', 'MRNA', 'PNW', 'IVZ',
    'PAYC', 'SWK', 'NCLH', 'ARE', 'ALGN', 'FDS', 'POOL', 'NWSA', 'AES', 'GNRC',
    'TECH', 'BAX', 'IPG', 'AOS', 'EPAM', 'CPB', 'CRL', 'MGM', 'MOS', 'TAP', 'LW',
    'DVA', 'FRT', 'LKQ', 'CAG', 'APA', 'MOH', 'SOLSV', 'MTCH', 'HSIC', 'MHK',
    'EMN'
]

CRYPTO_SYMBOLS = [
    'BTC-USD', 'ETH-USD', 'BNB-USD', 'SOL-USD', 'XRP-USD',
    'ADA-USD', 'DOGE-USD', 'DOT-USD', 'AVAX-USD', 'MATIC-USD',
    'SHIB-USD', 'LTC-USD', 'UNI-USD', 'LINK-USD', 'ATOM-USD',
    'USDT-USD', 'USDC-USD', 'TRX-USD', 'HYPE-USD', 'BCH-USD', 'XLM-USD', 'USDE-USD', 'LEO-USD', 'SUI-USD', 'HBAR-USD',
    'ZEC-USD', 'XMR-USD', 'TON-USD', 'DAI-USD', 'CRO-USD', 'TAO-USD',
    'MNT-USD', 'UNI-USD', 'AAVE-USD', 'WLFI-USD', 'RGB-USD', 'OKB-USD', 'USD1-USD', 'PEPE-USD',
    'PYUSD-USD', 'NEAR-USD', 'ENA-USD', 'ETC-USD', 'MEME-USD', 'APT-USD', 'ONDO-USD', 'PI-USD'
    'POL-USD', 'WLD-USD', 'ICP-USD', 'ASTER-USD', 'KCS-USD', 'ARB-USD', 'PUMP-USD', 'ALGO-USD',
    'TRUMP-USD', 'XAUT-USD', 'ATOM-USD', 'KAS-USD', 'IP-USD', 'VET-USD', 'JUP-USD', 'PAXG-USD',
    'SKY-USD', 'FLR-USD', 'SEI-USD', 'RENDER-USD', 'FIL-USD', 'BONK-USD', 'VIRTUAL-USD', 'PENGU-USD',
    'GT-USD', 'XDC-USD', 'IMX-USD', 'FDUS-USD', 'QNT-USD', 'DASH-USD', 'AERO-USD', 'RLUSD-USD', 'CAKE-USD',
    'SPX-USD', 'TIA-USD', 'INJ-USD', 'OP-USD', 'LDO-USD', 'STX-USD', 'NEXO-USD', 'MORPHO-USD',
    'GRT-USD', 'CRV-USD', 'FLOKI-USD', 'KAIA-USD', 'ZRO-USD', 'PYTH-USD', 'FET-USD', 'DEXE-USD', 'XTZ-USD', 'IOTA-USD',
    'ETHFI-USD', 'ENS-USD', 'SAND-USD', 'TWT-USD', 'STRK-USD', 'H-USD', 'XPL-USD', 'WIF-USD', 'CFX-USD', 'AB-USD',
    'PENDLE-USD', 'SYRUP-USD', 'THETA-USD', 'JASMY-USD', 'TUSD-USD', 'ZK-USD', 'GALA-USD', 'BTT-USD',
    'MYX-USD', 'MANA-USD', 'BSV-USD', 'RAY-USD', 'HNT-USD', 'A-USD', 'FLOW-USD', 'USDD-USD',
    'SUN-USD', 'S-USD', 'NFT-USD', 'EIGEN-USD', 'ATH-USD', 'JTO-USD', 'NEO-USD', 'GNO-USD', 
    'SNX-USD', 'JUST-USD', 'MERL-USD', 'COMP-USD', 'WAL-USD', 'RSR-USD', 'ZBCN-USD', 'ZRO-USD',
    'W-USD', 'DEEP-USD', 'CHZ-USD', 'ZEN-USD', 'APE-USD', 'ZORA-USD', 'DCR-USD', 'RUNE-USD', 'TRAC-USD', 'XEC-USD',
    'TOSHI-USD', 'AR-USD', 'FTT-USD', 'XCN-USD', 'FF-USD', 'EGLD-USD', 'BAT-USD', 'EURC-USD',
    'BRETT-USD', 'WEMIX-USD', 'LPT-USD', 'CHEEMS-USD', 'DYDX-USD', 'BEAM-USD', 'KAITO-USD', 'AXS-USD',
    'RON-USD', 'LUNC-USD', 'SUPER-USD', '1INCH-USD', 'CTC-USD', 'BERA-USD', 'CORE-USD', 'MOCA-USD',
    'OG-USD', 'USELESS-USD', 'LINEA-USD', 'AIOZ-USD', 'CVX-USD', 'AMP-USD', 'MET-USD', 'MX-USD',
    # Penambahan dari Gambar 17 (baru)
    'FORM-USD', 'QTUM-USD', 'PLUME-USD', 'AKT-USD', 'AXL-USD', 'KMNO-USD', 'PROM-USD', 'MOVE-USD',
    # Penambahan dari Gambar 18 (baru)
    'KSM-USD', 'GLM-USD', 'MOG-USD', 'SFP-USD', 'B-USD', 'SAHARA-USD', 'EUL-USD', 'TFUEL-USD',
    # Penambahan dari Gambar 19 (baru)
    'SNEK-USD', 'MINA-USD', 'CKB-USD', 'BABYDOGE-USD', 'STETH-USD', 'WSTETH-USD', 'WBTC-USD', 'UGOLD-USD', 'WBETH-USD',
    # Penambahan dari Gambar 20 (baru)
    'WETH-USD', 'WEETH-USD', 'AETHWETH-USD', 'USDS-USD', 'CBBTC-USD', 'EDLC-USD', 'ZETRIX-USD', 'SUSDE-USD'
    
]

# Mapping market → daftar simbol
MARKET_SYMBOLS = {
    'IHSG': set(IHSG_STOCKS),
    'SNP500': set(SNP500_STOCKS),
    'CRYPTO': set(CRYPTO_SYMBOLS)
}


def detect_market(ticker):
    if ticker.endswith('.JK'):
        return 'IHSG'
    elif ticker in SNP500_STOCKS:
        return 'SNP500'
    elif ticker in CRYPTO_SYMBOLS:
        return 'CRYPTO'
    else:
        return None

# === FILE UNTUK MANAJEMEN ALERT PER SAHAM ===
ENABLED_ALERTS_FILE = "enabled_alerts.json"
def load_enabled_alerts():
    if os.path.exists(ENABLED_ALERTS_FILE):
        try:
            with open(ENABLED_ALERTS_FILE, 'r') as f:
                return set(json.load(f).get("tickers", []))
        except:
            return set()
    return set()

def save_enabled_alert(ticker):
    alerts = load_enabled_alerts()
    alerts.add(ticker)
    with open(ENABLED_ALERTS_FILE, 'w') as f:
        json.dump({"tickers": list(alerts)}, f)
        

# ==========================================
# FUNGSI UTAMA: GENERATE SIGNALS DENGAN LOGIKA TRADINGVIEW
# ==========================================

def generate_signals_daily(data, start_date, end_date):
    """
    Generate sinyal BUY/SELL dengan logika tradingview.
    Perbaikan kritis: 
    - Bekerja untuk IHSG, SNP500, dan Crypto.
    - Menangani data yang sangat pendek.
    - Memastikan posisi terbuka selalu terdeteksi, bahkan untuk tren bullish panjang.
    """
    if data is None or len(data) < 5:  # Minimal 5 hari untuk analisis
        return pd.DataFrame()

    daily_data = data.copy()
    daily_data.index = pd.to_datetime(daily_data.index)
    daily_data = daily_data.sort_index()

    # === JIKA DATA HARIAN TERLALU PENDEK (kurang dari 30 hari), gunakan logika harian ===
    if len(daily_data) < 30:
        print(f"⚠️ Data terlalu pendek ({len(daily_data)} hari). Menggunakan logika harian.")
        return generate_signals_daily_fallback(daily_data)

    # === LOGIKA BULANAN (UNTUK DATA YANG CUKUP PANJANG) ===
    daily_data['YearMonth'] = daily_data.index.to_period('M')
    monthly_agg = daily_data.groupby('YearMonth').agg({
        'Open': 'first',
        'Close': 'last',
        'High': 'max',
        'Low': 'min'
    }).reset_index()

    # Pastikan minimal ada 2 bulan
    if len(monthly_agg) < 2:
        print(f"⚠️ Hanya {len(monthly_agg)} bulan data. Menggunakan logika harian.")
        return generate_signals_daily_fallback(daily_data)

    # Buat dictionary untuk akses cepat
    month_signals = {}
    for _, row in monthly_agg.iterrows():
        month_signals[row['YearMonth']] = {
            'bullish': row['Close'] > row['Open'],
            'bearish': row['Close'] < row['Open'],
            'open': row['Open'],
            'close': row['Close'],
            'high': row['High'],
            'low': row['Low']
        }

    signals = []
    in_position = False
    entry_price = None
    last_buy_month = None
    buy_execution_date = None

    # Iterasi bulan demi bulan
    for idx, row in monthly_agg.iterrows():
        current_month = row['YearMonth']
        prev_month = current_month - 1

        # === LOGIKA BUY ===
        if not in_position and prev_month in month_signals and month_signals[prev_month]['bullish']:
            entry_price = month_signals[prev_month]['open']
            in_position = True
            last_buy_month = current_month
            buy_execution_date = pd.to_datetime(f"{prev_month}-01") + pd.offsets.MonthEnd(0)
            signals.append({
                'AlertDate': buy_execution_date.strftime('%Y-%m-%d'),
                'BasedOnMonth': str(prev_month),
                'Signal': 'BUY',
                'Open': round(month_signals[prev_month]['open'], 2),
                'Close': round(month_signals[prev_month]['close'], 2),
                'Price': round(entry_price, 2),
                'PnL (%)': 0.0,
                'Hasil': 'Open',
                'Durasi (Bulan)': 0,
                'ExecutionDate': buy_execution_date.strftime('%Y-%m-%d'),
                'Run-up (%)': 0.0,
                'Drawdown (%)': 0.0,
                'is_active': True
            })

        # === LOGIKA SELL ===
        elif in_position and current_month in month_signals and month_signals[current_month]['bearish']:
            sell_price = month_signals[current_month]['open']
            pnl_pct = ((sell_price - entry_price) / entry_price) * 100
            pnl_pct = round(pnl_pct, 2)
            hasil = "Untung" if pnl_pct > 0 else "Rugi"
            duration_months = (current_month - last_buy_month).n
            sell_execution_date = pd.to_datetime(f"{current_month}-01") + pd.offsets.MonthEnd(0)

            # Hitung Run-up & Drawdown
            run_up_pct = 0.0
            drawdown_pct = 0.0
            try:
                if buy_execution_date is not None:
                    mask = (daily_data.index >= buy_execution_date) & (daily_data.index <= sell_execution_date)
                    period_data = daily_data[mask]
                    if not period_data.empty:
                        highest_high = period_data['High'].max()
                        lowest_low = period_data['Low'].min()
                        run_up_pct = round(((highest_high - entry_price) / entry_price) * 100, 2)
                        drawdown_pct = round(((lowest_low - entry_price) / entry_price) * 100, 2)
            except Exception as e:
                print(f"⚠️ Error hitung run-up/drawdown: {e}")

            signals.append({
                'AlertDate': sell_execution_date.strftime('%Y-%m-%d'),
                'BasedOnMonth': str(current_month),
                'Signal': 'SELL',
                'Open': round(month_signals[current_month]['open'], 2),
                'Close': round(month_signals[current_month]['close'], 2),
                'Price': round(sell_price, 2),
                'PnL (%)': pnl_pct,
                'Hasil': hasil,
                'Durasi (Bulan)': duration_months,
                'ExecutionDate': sell_execution_date.strftime('%Y-%m-%d'),
                'Run-up (%)': run_up_pct,
                'Drawdown (%)': drawdown_pct,
                'is_active': False
            })
            in_position = False
            entry_price = None
            buy_execution_date = None

    # === PASTIKAN POSISI TERBUKA SELALU ADA DI AKHIR DATA ===
    if in_position:
        last_date = daily_data.index[-1]
        last_high = daily_data['High'].iloc[-1]
        last_low = daily_data['Low'].iloc[-1]
        current_price = daily_data['Close'].iloc[-1]
        pnl_current = ((current_price - entry_price) / entry_price) * 100
        duration_current = (pd.Period(last_date, freq='M') - last_buy_month).n
        signals.append({
            'AlertDate': last_date.strftime('%Y-%m-%d'),
            'BasedOnMonth': str(pd.Period(last_date, freq='M')),
            'Signal': 'SELL',
            'Open': round(current_price, 2),
            'Close': round(current_price, 2),
            'Price': round(current_price, 2),
            'PnL (%)': round(pnl_current, 2),
            'Hasil': 'Open',
            'Durasi (Bulan)': duration_current,
            'ExecutionDate': last_date.strftime('%Y-%m-%d'),
            'Run-up (%)': round(((last_high - entry_price) / entry_price) * 100, 2),
            'Drawdown (%)': round(((last_low - entry_price) / entry_price) * 100, 2),
            'is_active': True
        })

    # === PERBAIKAN UNTUK TREND BULLISH PANJANG ===
    if not signals:
        # Jika tidak ada sinyal sama sekali, buat sinyal BUY berdasarkan data terakhir
        last_close = daily_data['Close'].iloc[-1]
        last_open = daily_data['Open'].iloc[-1]
        last_high = daily_data['High'].iloc[-1]
        last_low = daily_data['Low'].iloc[-1]
        last_date = daily_data.index[-1]

        signals.append({
            'AlertDate': last_date.strftime('%Y-%m-%d'),
            'BasedOnMonth': last_date.strftime('%Y-%m'),
            'Signal': 'BUY',
            'Open': round(last_open, 2),
            'Close': round(last_close, 2),
            'Price': round(last_open, 2),
            'PnL (%)': 0.0,
            'Hasil': 'Open',
            'Durasi (Bulan)': 0,
            'ExecutionDate': last_date.strftime('%Y-%m-%d'),
            'Run-up (%)': 0.0,
            'Drawdown (%)': 0.0,
            'is_active': True
        })

    if not signals:
        return pd.DataFrame()

    result_df = pd.DataFrame(signals)
    result_df = result_df.sort_values('AlertDate').reset_index(drop=True)
    result_df['BasedOnMonth'] = result_df['BasedOnMonth'].astype(str)

    # Geser AlertDate 1 bulan lebih awal
    result_df['AlertDate'] = pd.to_datetime(result_df['AlertDate']) - pd.DateOffset(months=1)
    result_df['AlertDate'] = result_df['AlertDate'].dt.strftime('%Y-%m-%d')
    result_df['BasedOnMonth'] = pd.to_datetime(result_df['AlertDate']).dt.to_period('M').astype(str)

    # Sesuaikan Price dengan Open bulan BasedOnMonth
    new_prices = []
    for _, row in result_df.iterrows():
        based_month = row['BasedOnMonth']
        if pd.Period(based_month, freq='M') in month_signals:
            new_price = month_signals[pd.Period(based_month, freq='M')]['open']
        else:
            new_price = row['Price']
        new_prices.append(round(new_price, 2))
    result_df['Price'] = new_prices

    # Kolom untuk web app
    cols = [
        'AlertDate', 'BasedOnMonth', 'Signal', 'Open', 'Close', 'Price',
        'PnL (%)', 'Hasil', 'Durasi (Bulan)', 'ExecutionDate',
        'Run-up (%)', 'Drawdown (%)', 'is_active'
    ]
    return result_df[cols]



def generate_signals_daily_fallback(daily_data):
    """
    Fallback jika data terlalu pendek (<30 hari).
    Deteksi tren naik berdasarkan kenaikan harga dari 10 hari lalu.
    """
    if daily_data is None or len(daily_data) < 10:
        return pd.DataFrame()

    signals = []
    current_price = daily_data['Close'].iloc[-1]
    # Ambil harga 10 hari lalu (atau sebanyak mungkin)
    lookback_days = min(10, len(daily_data) - 1)
    past_price = daily_data['Close'].iloc[-(lookback_days + 1)]

    # Jika harga naik > 5%, anggap bullish → BUY
    if current_price > past_price * 1.05:
        buy_price = daily_data['Open'].iloc[-1]
        signals.append({
            'AlertDate': daily_data.index[-1].strftime('%Y-%m-%d'),
            'BasedOnMonth': daily_data.index[-1].strftime('%Y-%m'),
            'Signal': 'BUY',
            'Open': round(daily_data['Open'].iloc[-1], 2),
            'Close': round(current_price, 2),
            'Price': round(buy_price, 2),
            'PnL (%)': 0.0,
            'Hasil': 'Open',
            'Durasi (Bulan)': 0,
            'ExecutionDate': daily_data.index[-1].strftime('%Y-%m-%d'),
            'Run-up (%)': 0.0,
            'Drawdown (%)': 0.0,
            'is_active': True
        })

    if not signals:
        return pd.DataFrame()

    result_df = pd.DataFrame(signals)
    result_df['BasedOnMonth'] = result_df['BasedOnMonth'].astype(str)
    cols = [
        'AlertDate', 'BasedOnMonth', 'Signal', 'Open', 'Close', 'Price',
        'PnL (%)', 'Hasil', 'Durasi (Bulan)', 'ExecutionDate',
        'Run-up (%)', 'Drawdown (%)', 'is_active'
    ]
    return result_df[cols]

# ==========================================
# FUNGSI BANTUAN (TETAP SAMA)
# ==========================================
def fetch_daily_data(ticker, start_date, end_date):
    """Ambil data harian lengkap dari Yahoo Finance"""
    try:
        extended_start = start_date - pd.DateOffset(months=2)
        extended_end = end_date + pd.DateOffset(months=2)
        data = yf.download(
            ticker,
            start=extended_start,
            end=extended_end + pd.DateOffset(days=1),
            interval="1d",
            auto_adjust=False,
            prepost=False
        )
        if data.empty:
            return None
        data.columns = [col[0] if isinstance(col, tuple) else col for col in data.columns]
        required_cols = ['Open', 'High', 'Low', 'Close']
        if not all(col in data.columns for col in required_cols):
            return None
        data = data[required_cols].copy()
        data.index = pd.to_datetime(data.index)
        return data.sort_index()
    except Exception as e:
        print(f"⚠ Error mengambil data {ticker}: {e}")
        return None

def get_market_cap_robust(ticker, close_price=None):
    try:
        t = yf.Ticker(ticker)
        info = t.info
        mc = info.get('marketCap')
        if mc is not None and mc > 0:
            currency = info.get('currency', 'IDR')
            if currency == 'USD':
                mc = mc * 15000
            return float(mc)
    except:
        pass
    try:
        if close_price is None:
            hist = yf.download(ticker, period="1d")
            if hist.empty:
                return None
            close_price = hist['Close'].iloc[-1]
        t = yf.Ticker(ticker)
        shares = t.info.get('sharesOutstanding')
        if shares is not None and shares > 0:
            return close_price * shares
    except:
        pass
    return None

def categorize_cap_size(market_cap_idr, threshold=20e12):
    if market_cap_idr is None:
        return "Unknown"
    elif market_cap_idr >= threshold:
        return "Big-Cap"
    else:
        return "Small-Cap"

# HAPUS baris ini:
# CACHE_FILE = "open_positions_cache10.csv"

# GANTI dengan fungsi berikut:
def get_cache_file(market):
    return f"open_positions_cache_{market.lower()}.csv"

def is_cache_valid(market):
    cache_file = get_cache_file(market)
    if not os.path.exists(cache_file):
        return False
    file_time = datetime.fromtimestamp(os.path.getmtime(cache_file))
    return datetime.now() - file_time < timedelta(hours=6)

def load_from_cache(market):
    cache_file = get_cache_file(market)
    try:
        df = pd.read_csv(cache_file)
        df['Open Since'] = pd.to_datetime(df['Open Since']).dt.strftime('%Y-%m-%d')
        return df
    except Exception as e:
        print(f"⚠ Error load cache untuk {market}: {e}")
        return None

def save_to_cache(df, market):
    cache_file = get_cache_file(market)
    try:
        df.to_csv(cache_file, index=False)
    except Exception as e:
        print(f"⚠ Error save cache untuk {market}: {e}")
        
def calculate_profit_probability_score(sell_signals, profit_target=20.0, max_duration=2):
    """Hitung probabilitas hanya untuk trade yang SUDAH SELESAI (bukan posisi terbuka)."""
    # Filter hanya SELL yang benar-benar menutup posisi (bukan estimasi)
    completed_trades = sell_signals[sell_signals['Hasil'] != 'Open']
    
    if completed_trades.empty:
        return {
            'Prob_Success': 0.0,
            'Composite_Score': 0.0,
            'Total_Trades': 0,
            'Profitable_Short_Trades': 0,
            'Avg_PnL': 0.0,
            'Avg_Duration': 0.0
        }
    
    # Filter trade yang profit ≥ target dan durasi ≤ max_duration
    profitable_short = completed_trades[
        (completed_trades['PnL (%)'] >= profit_target) &
        (completed_trades['Durasi (Bulan)'] <= max_duration)
    ]
    
    total_trades = len(completed_trades)
    profitable_short_count = len(profitable_short)
    
    # Hindari pembagian dengan nol
    if total_trades == 0:
        raw_prob = 0.0
    else:
        raw_prob = profitable_short_count / total_trades
    
    # Wilson Score Interval (dengan fallback)
    if total_trades == 0:
        adjusted_prob = 0.0
    else:
        z = 1.96  # 95% confidence
        denominator = 1 + z**2 / total_trades
        centre_adjusted_probability = (raw_prob + z**2 / (2 * total_trades)) / denominator
        adjusted_standard_deviation = math.sqrt(
            (raw_prob * (1 - raw_prob) + z**2 / (4 * total_trades)) / total_trades
        ) / denominator
        lower_bound = centre_adjusted_probability - z * adjusted_standard_deviation
        adjusted_prob = max(lower_bound, 0.0)
    
    # Rata-rata PnL dan Durasi (dengan fallback)
    avg_pnl = completed_trades['PnL (%)'].mean() if not completed_trades.empty else 0.0
    avg_duration = completed_trades['Durasi (Bulan)'].mean() if not completed_trades.empty else 0.0
    
    # Normalisasi (hindari NaN)
    norm_pnl = 0.0
    if not math.isnan(avg_pnl):
        norm_pnl = min(max(avg_pnl / 20.0, 0), 1)
    
    norm_duration = 0.0
    if not math.isnan(avg_duration):
        norm_duration = min(max((5.0 - avg_duration) / 4.5, 0), 1)
    
    # Composite Score
    composite_score = 0.5 * adjusted_prob + 0.3 * norm_pnl + 0.2 * norm_duration
    composite_score = min(max(composite_score, 0.0), 1.0)
    
    return {
        'Prob_Success': round(adjusted_prob, 4),
        'Composite_Score': round(composite_score, 4),
        'Total_Trades': total_trades,
        'Profitable_Short_Trades': profitable_short_count,
        'Avg_PnL': round(avg_pnl, 2),
        'Avg_Duration': round(avg_duration, 2)
    }

def scan_and_rank_open_positions(send_alerts=False):
    print("🔍 Memindai seluruh saham IHSG untuk posisi BUY terbuka...")
    if is_cache_valid():
        print("✅ Menggunakan hasil cache.")
        return load_from_cache()

    today = datetime.today()
    start_date = today - pd.DateOffset(years=5)
    end_date = today
    ranking_data = []

    symbols = MARKET_SYMBOLS.get('IHSG', [])
    for ticker in symbols:
        try:
            daily_data = fetch_daily_data(ticker, start_date, end_date)
            if daily_data is None:
                continue
            signals = generate_signals_daily(daily_data, start_date, end_date)
            if signals.empty:
                continue

            # Cek apakah posisi terakhir adalah BUY yang masih terbuka
            last_signal = signals.iloc[-1]
            if last_signal['Signal'] == 'BUY' or (last_signal['Signal'] == 'SELL' and last_signal['Hasil'] == 'Open'):
                # Ambil semua SELL yang selesai untuk perhitungan skor
                sell_signals = signals[(signals['Signal'] == 'SELL') & (signals['Hasil'] != 'Open')]
                if len(sell_signals) < 3:
                    continue

                latest_close = daily_data['Close'].iloc[-1]
                market_cap = get_market_cap_robust(ticker, close_price=latest_close)
                cap_category = categorize_cap_size(market_cap)
                score_info = calculate_profit_probability_score(sell_signals)
                # === KIRIM TELEGRAM ALERT (HANYA SEKALI PER SAHAM) ===
                if send_alerts:  
                    sent_alerts = load_sent_alerts()
                    if ticker not in sent_alerts:  # ← Hanya kirim jika belum pernah dikirim
                        enabled_alerts = set()
                        data = load_user_alerts()
                        for user_id, info in data.items():
                            enabled_alerts.update(info["tickers"])
                   
                    if ticker in enabled_alerts:  # ← Hanya kirim jika diaktifkan
                        open_since = signals[signals['Signal'] == 'BUY'].iloc[-1]['AlertDate'] if not signals[signals['Signal'] == 'BUY'].empty else last_signal['AlertDate']
                        message = (
                            f"🚨 <b>SNIPER RYAN ALERT</b> 🚨\n"
                            f"<b>Saham</b>: {ticker}\n"
                            f"<b>Sinyal</b>: BUY\n"
                            f"<b>Open Sejak</b>: {open_since}\n"
                            f"<b>Skor Komposit</b>: {score_info['Composite_Score']:.3f}\n"
                            f"<b>Probabilitas Profit ≥20%</b>: {score_info['Prob_Success']:.2%}\n"
                            f"<b>Avg PnL Historis</b>: {score_info['Avg_PnL']:.2f}%\n"
                            f"\n📊 Pantau terus pergerakannya!"
                        )
                        send_telegram_message(message)
                    
                    
                        save_sent_alert(ticker)

                ranking_data.append({
                    'Ticker': ticker,
                    'Cap Size': cap_category,
                    'Market Cap (IDR)': market_cap,
                    'Composite_Score': score_info['Composite_Score'],
                    'Prob_Success': score_info['Prob_Success'],
                    'Avg_PnL': score_info['Avg_PnL'],
                    'Avg_Duration': score_info['Avg_Duration'],
                    'Total_Trades': score_info['Total_Trades'],
                    'Open Since': signals[signals['Signal'] == 'BUY'].iloc[-1]['AlertDate'] if not signals[signals['Signal'] == 'BUY'].empty else last_signal['AlertDate']
                })
        except Exception as e:
            continue

    if not ranking_data:
        return None
    df = pd.DataFrame(ranking_data)
    df = df.sort_values(by='Composite_Score', ascending=False).reset_index(drop=True)
    save_to_cache(df)
    return df

def scan_and_rank_open_positions_by_market(market):
    """Pindai dan rangking posisi BUY terbuka untuk market tertentu."""
    # === GUNAKAN CACHE JIKA VALID ===
    if is_cache_valid(market):
        cached_df = load_from_cache(market)
        if cached_df is not None:
            return cached_df.reset_index(drop=True)

    # === JIKA TIDAK ADA CACHE, LAKUKAN PEMINDAIAN ===
    print(f"🔍 Memindai {market}...")
    symbols = list(MARKET_SYMBOLS.get(market, []))
    if not symbols:
        return None

    today = datetime.today()
    start_date = today - pd.DateOffset(years=5)
    end_date = today
    ranking_data = []

    for ticker in symbols:
        try:
            daily_data = fetch_daily_data(ticker, start_date, end_date)
            if daily_data is None:
                continue
            signals = generate_signals_daily(daily_data, start_date, end_date)
            if signals.empty:
                continue

            last_signal = signals.iloc[-1]
            if last_signal['Signal'] == 'BUY' or (last_signal['Signal'] == 'SELL' and last_signal['Hasil'] == 'Open'):
                sell_signals = signals[(signals['Signal'] == 'SELL') & (signals['Hasil'] != 'Open')]
                if len(sell_signals) < 3:
                    continue

                latest_close = daily_data['Close'].iloc[-1]
                market_cap = get_market_cap_robust(ticker, close_price=latest_close)
                cap_category = categorize_cap_size(market_cap) if market == 'IHSG' else market
                score_info = calculate_profit_probability_score(sell_signals)

                buy_signals = signals[signals['Signal'] == 'BUY']
                open_since = buy_signals.iloc[-1]['AlertDate'] if not buy_signals.empty else last_signal['AlertDate']

                ranking_data.append({
                    'Ticker': ticker,
                    'Cap Size': cap_category,
                    'Market': market,
                    'Composite_Score': score_info['Composite_Score'],
                    'Prob_Success': score_info['Prob_Success'],
                    'Avg_PnL': score_info['Avg_PnL'],
                    'Open Since': open_since
                })
        except Exception as e:
            print(f"❌ Gagal proses {ticker}: {e}")
            continue

    if not ranking_data:
        return None

    df = pd.DataFrame(ranking_data)
    df = df.sort_values(by='Composite_Score', ascending=False).reset_index(drop=True)

    # === SIMPAN KE CACHE ===
    save_to_cache(df, market)
    print(f"✅ {len(df)} saham/aset dengan sinyal BUY ditemukan untuk {market}.")
    return df

def process_single_stock_20years(ticker):
    os.makedirs(ANALYSIS_CACHE_DIR, exist_ok=True)
    cache_file = os.path.join(ANALYSIS_CACHE_DIR, f"{ticker.replace('.JK', '').replace('-USD', '')}_20y.csv")
    
    # Cek cache (jika file < 24 jam)
    if os.path.exists(cache_file):
        file_time = datetime.fromtimestamp(os.path.getmtime(cache_file))
        if (datetime.now() - file_time).total_seconds() < 24 * 3600:
            return pd.read_csv(cache_file)
        
    print(f"\n🔍 Memproses histori 20 tahun untuk saham: {ticker}")
    today = datetime.today()
    start_date = today - pd.DateOffset(years=20)
    end_date = today
    try:
        daily_data = fetch_daily_data(ticker, start_date, end_date)
        if daily_data is None:
            print(f"❌ Tidak ada data untuk {ticker}")
            return pd.DataFrame()
        signals = generate_signals_daily(daily_data, start_date, end_date)
        if signals.empty:
            print(f"❌ Tidak ada sinyal ditemukan untuk {ticker}")
            return pd.DataFrame()
        display_alerts_summary(signals, ticker)
        save_alerts_to_csv(signals, ticker)
        return signals
    except Exception as e:
        print(f"⚠ Error memproses {ticker}: {e}")
        return pd.DataFrame()
    signals.to_csv(cache_file, index=False)
    return signals

def display_alerts_summary(alerts, ticker):
    if alerts is None or alerts.empty:
        return
    print("\n" + "="*180)
    print(f"📊 RINGKASAN ALERT SISTEM 'SNIPER RYAN' - {ticker} (20 TAHUN)")
    print("="*180)
    buy_count = len(alerts[alerts['Signal'] == 'BUY'])
    sell_signals = alerts[alerts['Signal'] == 'SELL']
    sell_count = len(sell_signals)
    print(f"📈 Total BUY signals: {buy_count}")
    print(f"📉 Total SELL signals: {sell_count}")
    print(f"📊 Total sinyal: {len(alerts)}")
    if sell_count > 0:
        win_count = len(sell_signals[sell_signals['Hasil'] == 'Untung'])
        win_rate = (win_count / sell_count) * 100
        avg_pnl = sell_signals['PnL (%)'].mean()
        avg_duration = sell_signals['Durasi (Bulan)'].mean()
        avg_runup = sell_signals['Run-up (%)'].mean()
        avg_drawdown = sell_signals['Drawdown (%)'].mean()
        returns = sell_signals['PnL (%)'].values
        avg_return = returns.mean()
        std_dev = returns.std(ddof=1)
        sharpe_ratio = avg_return / std_dev if std_dev != 0 else 0.0
        negative_returns = returns[returns < 0]
        downside_std = negative_returns.std(ddof=1) if len(negative_returns) > 0 else 0.0
        sortino_ratio = avg_return / downside_std if downside_std != 0 else 0.0
        total_profit = sum(returns[returns > 0]) if any(returns > 0) else 0.0
        total_loss = abs(sum(returns[returns < 0])) if any(returns < 0) else 0.0
        profit_factor = total_profit / total_loss if total_loss != 0 else float('inf')
        margin_call = 0
        print(f"✅ Win Rate: {win_rate:.2f}% ({win_count} dari {sell_count} trade)")
        print(f"📈 Rata-rata PnL: {avg_pnl:.2f}%")
        print(f"🚀 Rata-rata Run-up: {avg_runup:.2f}%")
        print(f"🔻 Rata-rata Drawdown: {avg_drawdown:.2f}%")
        print(f"⏳ Rata-rata Durasi: {avg_duration:.2f} bulan")
        print(f"📊 Rasio Sharpe: {sharpe_ratio:.3f}")
        print(f"📉 Rasio Sortino: {sortino_ratio:.3f}")
        print(f"💰 Faktor Profit: {profit_factor:.2f}")
        print(f"⚠ Margin Call: {margin_call}")
        print(f"\n🆕 Semua Sinyal (20 Tahun Terakhir):")
        for _, row in alerts.iterrows():
            open_val = int(row['Open']) if row['Open'] == int(row['Open']) else round(row['Open'], 2)
            close_val = int(row['Close']) if row['Close'] == int(row['Close']) else round(row['Close'], 2)
            price_val = int(row['Price']) if row['Price'] == int(row['Price']) else round(row['Price'], 2)
            durasi_val = row['Durasi (Bulan)'] if pd.notna(row['Durasi (Bulan)']) else ''
            runup_val = f"{row['Run-up (%)']:.2f}%" if pd.notna(row['Run-up (%)']) else '-'
            drawdown_val = f"{row['Drawdown (%)']:.2f}%" if pd.notna(row['Drawdown (%)']) else '-'
            if row['Signal'] == 'SELL':
                print(f" {row['AlertDate']} | {row['Signal']} | BasedOn: {row['BasedOnMonth']} | Open: {open_val} | Close: {close_val} | Price: {price_val} | PnL: {row['PnL (%)']}% | Hasil: {row['Hasil']} | Durasi: {durasi_val} bln | Run-up: {runup_val} | Drawdown: {drawdown_val}")
            else:
                print(f" {row['AlertDate']} | {row['Signal']} | BasedOn: {row['BasedOnMonth']} | Open: {open_val} | Close: {close_val} | Price: {price_val}")
    else:
        print(f"\n🆕 Semua Sinyal (20 Tahun Terakhir):")
        for _, row in alerts.iterrows():
            open_val = int(row['Open']) if row['Open'] == int(row['Open']) else round(row['Open'], 2)
            close_val = int(row['Close']) if row['Close'] == int(row['Close']) else round(row['Close'], 2)
            price_val = int(row['Price']) if row['Price'] == int(row['Price']) else round(row['Price'], 2)
            runup_val = f"{row['Run-up (%)']:.2f}%" if pd.notna(row['Run-up (%)']) else '-'
            drawdown_val = f"{row['Drawdown (%)']:.2f}%" if pd.notna(row['Drawdown (%)']) else '-'
            print(f" {row['AlertDate']} | {row['Signal']} | BasedOn: {row['BasedOnMonth']} | Open: {open_val} | Close: {close_val} | Price: {price_val} | Run-up: {runup_val} | Drawdown: {drawdown_val}")

def save_alerts_to_csv(alerts_df, ticker):
    if alerts_df is None or alerts_df.empty:
        return
    today_str = datetime.now().strftime("%Y%m%d")
    filename = f"{ticker.replace('.JK', '')}alert10_history{today_str}.csv"
    output_data = alerts_df.copy()
    sell_signals = alerts_df[alerts_df['Signal'] == 'SELL']
    if not sell_signals.empty:
        total_trades = len(sell_signals)
        win_trades = len(sell_signals[sell_signals['Hasil'] == 'Untung'])
        win_rate = (win_trades / total_trades) * 100 if total_trades > 0 else 0
        avg_pnl = sell_signals['PnL (%)'].mean()
        avg_duration = sell_signals['Durasi (Bulan)'].mean()
        summary_row = {
            'AlertDate': '',
            'BasedOnMonth': '',
            'Signal': 'SUMMARY',
            'Open': '',
            'Close': '',
            'Price': '',
            'PnL (%)': round(avg_pnl, 2),
            'Hasil': f"Win Rate: {win_rate:.2f}%",
            'Durasi (Bulan)': round(avg_duration, 2),
            'ExecutionDate': '',
            'Run-up (%)': '',
            'Drawdown (%)': ''
        }
        output_data = pd.concat([
            output_data,
            pd.DataFrame([{}]),
            pd.DataFrame([summary_row])
        ], ignore_index=True)
    try:
        output_data.to_csv(filename, index=False, na_rep='')
        print(f"\n📁 File CSV berhasil disimpan: {filename}")
    except Exception as e:
        print(f"\n⚠ Gagal menyimpan file CSV: {e}")