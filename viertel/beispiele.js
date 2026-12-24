// Beispiele für die Galerie. Die Bilder in bsp/ sind vorab gezeichnet: nach Änderungen tools/beispiele_zeichnen.js laufen lassen.
window.BEISPIELE=[
 {id:'hamburg',strasse:'Clemens-Schultz-Straße',teil:'St. Pauli',ort:['Hamburg','DE','Hamburg',53.5507,9.993],lat:53.5525,lon:9.9640,z1:'st. pauli',z2:'hamburg',motiv:'hafen',f:'schwarz',palette:'neon'},
 {id:'newyork',strasse:'Broadway',teil:'Manhattan',ort:['New York','US','',40.714,-74.006],lat:40.7568,lon:-73.9862,z1:'manhattan',z2:'new york',motiv:'skyline',f:'weiss',palette:'klassik'},
 {id:'rom',strasse:'Via del Corso',teil:'Centro Storico',ort:['Rom','IT','',41.892,12.511],lat:41.9010,lon:12.4800,z1:'centro storico',z2:'rom',motiv:'tempel',f:'schwarz',palette:'klassik'},
 {id:'berlin',strasse:'Oranienstraße',teil:'Kreuzberg',ort:['Berlin','DE','Berlin',52.5244,13.4105],lat:52.5010,lon:13.4190,z1:'kreuzberg',z2:'berlin',motiv:'skyline',f:'weiss',palette:'neon'},
 {id:'paris',strasse:'Rue de Rivoli',teil:'Le Marais',ort:['Paris','FR','',48.853,2.349],lat:48.8570,lon:2.3541,z1:'le marais',z2:'paris',motiv:'kirche',f:'schwarz',palette:'klassik'},
 {id:'istanbul',strasse:'İstiklal Caddesi',teil:'Beyoğlu',ort:['Istanbul','TR','',41.014,28.95],lat:41.0335,lon:28.9775,z1:'beyoglu',z2:'istanbul',motiv:'kuppeln',f:'weiss',palette:'neon'},
 {id:'barcelona',strasse:'La Rambla',teil:'El Raval',ort:['Barcelona','ES','',41.389,2.159],lat:41.3809,lon:2.1734,z1:'el raval',z2:'barcelona',motiv:'strand',f:'schwarz',palette:'klassik'},
 {id:'tokio',strasse:'Omotesandō',teil:'Shibuya',ort:['Tokio','JP','',35.69,139.692],lat:35.6672,lon:139.7080,z1:'shibuya',z2:'tokio',motiv:'pagode',f:'weiss',palette:'neon'},
 {id:'london',strasse:'Strand',teil:'Covent Garden',ort:['London','GB','',51.509,-0.126],lat:51.5110,lon:-0.1195,z1:'covent garden',z2:'london',motiv:'bruecke',f:'schwarz',palette:'klassik'},
 {id:'rio',strasse:'Avenida Atlântica',teil:'Copacabana',ort:['Rio de Janeiro','BR','',-22.911,-43.206],lat:-22.9720,lon:-43.1835,z1:'copacabana',z2:'rio',motiv:'strand',f:'weiss',palette:'neon'},
 {id:'amsterdam',strasse:'Prinsengracht',teil:'Jordaan',ort:['Amsterdam','NL','',52.374,4.89],lat:52.3720,lon:4.8845,z1:'jordaan',z2:'amsterdam',motiv:'windmuehle',f:'schwarz',palette:'klassik'},
 {id:'kapstadt',strasse:'Long Street',teil:'',ort:['Kapstadt','ZA','',-33.926,18.423],lat:-33.9205,lon:18.4205,z1:'kapstadt',z2:'',motiv:'berge',f:'weiss',palette:'neon'}
].map(b=>({...b,adresse:`${b.strasse}, ${b.ort[0]}${b.teil?'-'+b.teil:''}`}));
