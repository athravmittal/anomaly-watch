import math
import torch
from torch import nn

class RecurrentAE(nn.Module):
    def __init__(self, features, hidden=24, layers=1, dropout=.1, **_):
        super().__init__()
        self.encoder=nn.LSTM(features,hidden,layers,batch_first=True,dropout=dropout if layers>1 else 0)
        self.decoder=nn.LSTM(hidden,hidden,layers,batch_first=True,dropout=dropout if layers>1 else 0)
        self.output=nn.Linear(hidden,features)
    def forward(self,x,mask):
        packed=nn.utils.rnn.pack_padded_sequence(x,mask.sum(1).cpu(),batch_first=True,enforce_sorted=False)
        _,(h,c)=self.encoder(packed)
        latent=h[-1].unsqueeze(1).expand(-1,x.size(1),-1)
        decoded,_=self.decoder(latent,(h,c))
        return self.output(decoded),None

class TransformerAE(nn.Module):
    def __init__(self,features,hidden=24,layers=1,dropout=.1,sequenceLength=24,**_):
        super().__init__()
        self.embedding=nn.Linear(features,hidden)
        position=torch.arange(sequenceLength).unsqueeze(1)
        div=torch.exp(torch.arange(0,hidden,2)*(-math.log(10000)/hidden))
        pe=torch.zeros(sequenceLength,hidden);pe[:,0::2]=torch.sin(position*div);pe[:,1::2]=torch.cos(position*div)
        self.register_buffer('position',pe.unsqueeze(0))
        self.encoder=nn.TransformerEncoder(nn.TransformerEncoderLayer(hidden,4,hidden*2,dropout,batch_first=True),layers,enable_nested_tensor=False)
        self.bottleneck=nn.Linear(hidden,hidden//2)
        self.expand=nn.Linear(hidden//2,hidden)
        self.decoder=nn.TransformerDecoder(nn.TransformerDecoderLayer(hidden,4,hidden*2,dropout,batch_first=True),layers)
        self.output=nn.Linear(hidden,features)
    def forward(self,x,mask):
        p=self.position[:,:x.size(1)]
        encoded=self.encoder(self.embedding(x)+p,src_key_padding_mask=~mask)
        context=(encoded*mask.unsqueeze(-1)).sum(1)/mask.sum(1,keepdim=True)
        memory=self.expand(torch.tanh(self.bottleneck(context))).unsqueeze(1)
        queries=p.expand(x.size(0),-1,-1)
        return self.output(self.decoder(queries,memory,tgt_key_padding_mask=~mask)),None

class HybridAE(nn.Module):
    def __init__(self,features,hidden=24,layers=1,dropout=.1,**_):
        super().__init__()
        self.encoder=nn.LSTM(features,hidden,layers,batch_first=True,dropout=dropout if layers>1 else 0)
        self.attention=nn.Sequential(nn.Linear(hidden,hidden//2),nn.Tanh(),nn.Linear(hidden//2,1))
        self.decoder=nn.LSTM(hidden,hidden,layers,batch_first=True)
        self.output=nn.Linear(hidden,features)
    def forward(self,x,mask):
        encoded,_=self.encoder(x)
        logits=self.attention(encoded).squeeze(-1).masked_fill(~mask,-1e9)
        weights=torch.softmax(logits,dim=1)
        context=(encoded*weights.unsqueeze(-1)).sum(1)
        decoded,_=self.decoder(context.unsqueeze(1).expand(-1,x.size(1),-1))
        return self.output(decoded),weights

MODELS={'lstm':RecurrentAE,'transformer':TransformerAE,'hybrid':HybridAE}
