# SombrasWD2

Mod para **Watch Dogs 2 no PC** que corrige a oscilação da luz ambiente. O sintoma típico é ver sombras, céu e fachadas piscando juntos, mesmo com a câmera parada. A correção mantém a qualidade gráfica e não precisa de DLLs, ReShade ou ajustes no driver.

O projeto gera `patch3.dat` e `patch3.fat` a partir dos shaders da sua cópia do jogo. **Os arquivos do jogo não são distribuídos neste repositório.** Gerar o pacote não instala o mod.

## Compatibilidade

- Testado na campanha da versão Steam para Windows, com Direct3D 11 e uma GeForce RTX 4060 Laptop. A correção visual foi confirmada nessa configuração.
- Para gerar o pacote, use [Python 3.10 ou mais recente](https://www.python.org/downloads/windows/). Não há dependências externas.
- O gerador só aceita as duas versões de shader identificadas no código. Outras edições e GPUs não foram validadas.
- Uso recomendado: campanha offline. O multijogador não foi testado.

## 1. Gerar o mod

1. Feche o jogo. Na biblioteca da Steam, clique com o botão direito em **Watch Dogs 2 → Gerenciar → Explorar arquivos locais**.
2. No GitHub, escolha **Code → Download ZIP**. Extraia a pasta, renomeie `SombrasWD2-main` para `SombrasWD2` e coloque-a na pasta do jogo, **ao lado de** `data_win64`.
3. Confira se os caminhos estão assim:

   ```text
   Watch_Dogs2\
   ├── bin\
   ├── data_win64\
   │   ├── shadersobj.dat
   │   ├── shadersobj.fat
   │   ├── patch.dat
   │   └── patch.fat
   └── SombrasWD2\
       ├── README.md
       └── src\
           ├── gerar.py
           └── pacote.py
   ```

4. Abra o PowerShell na pasta `Watch_Dogs2` e execute:

   ```powershell
   python -B .\SombrasWD2\src\gerar.py
   ```

   Se o Windows não reconhecer `python`, tente `py -3` no lugar de `python`.

Ao concluir, o gerador mostra `Pacote gerado e relido em` e o caminho de `SombrasWD2\arquivos`. Só prossiga se a geração terminar com sucesso.

## 2. Instalar na campanha offline

1. Na Steam, abra **Watch Dogs 2 → Propriedades → Geral → Opções de inicialização**. Acrescente `-eac_launcher`, separado dos outros argumentos por um espaço. Essa opção inicia o jogo sem Easy Anti-Cheat e desativa o multijogador. Não desinstala o serviço nem desconecta o Ubisoft Connect.
2. Inicie o jogo **antes de copiar os arquivos**. Confirme o aviso de multijogador desativado e feche o jogo. Se não conseguir confirmar, confira as opções de inicialização antes de continuar.
3. Verifique se `data_win64` já contém `patch3.dat` ou `patch3.fat`. **Se qualquer um existir, pare.** Outro mod pode usar o mesmo nome. Não sobrescreva arquivos nem misture pares de mods diferentes.
4. Copie `patch3.dat` e `patch3.fat` de `SombrasWD2\arquivos` diretamente para `data_win64`, ao lado de `patch2.dat` e `patch2.fat`.
5. Abra a campanha e compare uma cena externa onde o problema ocorria. Observe primeiro com a câmera parada e depois gire entre o céu e as fachadas. Mantenha as mesmas configurações gráficas para comparar.

## Desinstalar e voltar ao modo online

Feche o jogo. Remova de `data_win64` **apenas os dois arquivos `patch3` que você copiou**. Depois, remova `-eac_launcher` das opções da Steam e reinicie o jogo. Não apague `patch`, `patch2`, `shadersobj` ou arquivos do Easy Anti-Cheat.

## Solução de problemas

- **`FileNotFoundError`:** confira se `SombrasWD2` e `data_win64` estão no mesmo nível. Uma pasta extra criada ao descompactar o ZIP impede o gerador de encontrar o jogo.
- **Shader diferente, índice incompatível ou `KeyError`:** a instalação não corresponde à versão reconhecida. Não ignore a verificação nem instale arquivos de uma tentativa anterior.
- **Uma superfície ainda pisca ou uma sombra desaparece a uma distância fixa:** pode ser sobreposição de geometria ou mudança de nível de detalhe. Este mod trata a instabilidade da iluminação do céu, não todos os defeitos de renderização.

## Como funciona

O shader de computação `SkyLightComputation` usa 256 threads para somar a luz do céu em oito etapas. Sem sincronização, uma etapa pode ler resultados incompletos da anterior no buffer `SkyTempAccumulationBuffer`.

O [gerador](src/gerar.py) insere nove instruções `sync_uglobal_t`: uma antes de cada etapa e outra antes da leitura final. As barreiras ficam fora dos blocos condicionais para que todas as threads participem. O restante das instruções de iluminação permanece igual.

O [módulo de pacotes](src/pacote.py) lê os arquivos FAT5/DAT originais e monta um pacote separado com as variantes do jogo base e da atualização. O gerador verifica os hashes SHA-256 de entrada e saída e relê o pacote antes de entregá-lo. Não escreve em `data_win64`, nos saves ou no perfil gráfico.

## Referências

- [PCGamingWiki — Watch Dogs 2](https://www.pcgamingwiki.com/wiki/Watch_Dogs_2): sintomas em GPUs RTX e opções de inicialização.
- [WD2 Sky Flicker Fix, de Deepo](https://www.nexusmods.com/watchdogs2/mods/387): diagnóstico do shader e referência à correção nativa de Miru.
- [disrupt-bigfile](https://docs.rs/disrupt-bigfile/): formato FAT5 e compressão LZ4LW.
- [Microsoft Learn — `sync` no Shader Model 5](https://learn.microsoft.com/en-us/windows/win32/direct3dhlsl/sync--sm5---asm-): sincronização de threads e memória.

Projeto independente, sem vínculo com a Ubisoft ou a NVIDIA.
