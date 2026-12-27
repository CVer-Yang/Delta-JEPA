import torch
from torch import nn


class FutureActionRefiner(nn.Module):
    def __init__(self, input_dim, latent_dim, steps, action_size, config):
        super().__init__()
        self.scale = config.scale
        self.time_embedding = nn.Parameter(torch.empty(1, steps, latent_dim))
        nn.init.normal_(self.time_embedding, std=0.02)
        self.query = nn.Linear(input_dim, latent_dim)
        self.attention = nn.MultiheadAttention(latent_dim, config.heads, batch_first=True)
        width = input_dim + latent_dim + action_size
        self.residual = nn.Sequential(
            nn.LayerNorm(width), nn.Linear(width, 512), nn.GELU(),
            nn.Linear(512, 512), nn.GELU(), nn.Linear(512, action_size),
        )
        nn.init.zeros_(self.residual[-1].weight)
        nn.init.zeros_(self.residual[-1].bias)

    def forward(self, inputs, coarse, changes):
        tokens = changes + self.time_embedding
        context, _ = self.attention(self.query(inputs).unsqueeze(1), tokens, tokens, need_weights=False)
        combined = torch.cat([inputs, context.squeeze(1), coarse.flatten(1)], dim=1)
        delta = self.scale * self.residual(combined).float().tanh().reshape_as(coarse)
        return (coarse.float() + delta).clamp(-1, 1)
