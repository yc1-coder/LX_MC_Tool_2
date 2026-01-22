import pandas as pd
import dash
import hashlib  #颜色库
from dash import dcc, html
from dash.dependencies import Input, Output
import plotly.graph_objects as go
import sys
import os


def resource_path(relative_path):
    """获取资源文件的绝对路径"""
    try:
        # PyInstaller创建临时文件夹，将路径存储在_MEIPASS中
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


# 读取数据
def load_data():
    try:
        excel_path = resource_path('output.xlsx')
        df_eff = pd.read_excel(excel_path, sheet_name='Eff_data')
        df_s1p = pd.read_excel(excel_path, sheet_name='S1p_data')
        df_std = pd.read_excel(excel_path, sheet_name='Eff_data')
        df_comp = pd.read_excel(excel_path, sheet_name='Com_data')
        return df_eff, df_s1p, df_std, df_comp
    except Exception as e:
        print(f"Error loading data: {e}")
        return None, None, None, None


# 初始化数据
df_eff, df_s1p, df_std, df_comp = load_data()
if df_eff is None:
    raise Exception("Failed to load data")

# 处理X轴数据
X_eff = [float(x) for x in df_eff.columns[3:]]
X_s1p = [float(x) for x in df_s1p.columns[3:]]
X_com = [float(x) for x in df_comp.columns[3:]]

# 获取所有唯一的Config值
configs = sorted(df_eff['Config'].unique())


# 创建数据字典
def create_data_dict(df):
    data_dict = {}
    for config in configs:
        config_data = df[df['Config'] == config]
        serials = sorted(config_data['Serial Number'].unique())
        data_dict[config] = {}
        for serial in serials:
            serial_data = config_data[config_data['Serial Number'] == serial]
            test_cases = sorted(serial_data['Test Case'].unique())
            data_dict[config][serial] = test_cases
    return data_dict


data_dict = create_data_dict(df_eff)

# 创建Dash应用
app = dash.Dash(__name__)


def get_color_for_name(name):
    """
    根据名称生成固定颜色
    :param name: 数据组合名称 (e.g., "Config_SerialNumber_TestCase")
    :return: 颜色十六进制值
    """
    # 预定义颜色列表
    color_palette = [
        '#1f77b4',  # 蓝色
        '#ff7f0e',  # 橙色
        '#2ca02c',  # 绿色
        '#d62728',  # 红色
        '#9467bd',  # 紫色
        '#8c564b',  # 棕色
        '#e377c2',  # 粉色
        '#7f7f7f',  # 灰色
        '#bcbd22',  # 黄绿色
        '#17becf',  # 青色
        '#aec7e8',  # 浅蓝色
        '#ffbb78',  # 浅橙色
        '#98df8a',  # 浅绿色
        '#ff9896',  # 浅红色
        '#c5b0d5',  # 浅紫色
        '#c49c94',  # 浅棕色
        '#f7b6d3',  # 浅粉色
        '#dbdb8d',  # 浅黄绿色
        '#9edae5',  # 浅青色
        '#ad494a',  # 深红色
        '#8c6d31',  # 深棕色
        '#e7ba52',  # 金黄色
        '#843c39',  # 深红棕色
        '#393b79',  # 深蓝色
        '#5254a3',  # 中蓝色
        '#6b6ecf',  # 中紫色
        '#9c9ede',  # 浅蓝紫色
        '#637939',  # 深绿色
        '#8ca252',  # 中绿色
        '#b5cf6b',  # 浅绿色
        '#bd9e39',  # 橄榄色
        '#e7ba52',  # 金色
        '#e7cb94',  # 浅金色
        '#843c39',  # 深红褐色
        '#ad494a',  # 中红褐色
        '#d6616b',  # 中粉红色
        '#e7969c',  # 浅粉红色
        '#7b4173',  # 深紫红色
        '#a55194',  # 中紫红色
        '#ce6dbd',  # 浅紫红色
        '#de9ed6',  # 淡紫红色
    ]

    # 使用哈希值作为索引，确保相同名称总是得到相同颜色
    hash_object = hashlib.md5(name.encode())
    hash_hex = hash_object.hexdigest()
    index = int(hash_hex, 16) % len(color_palette)

    return color_palette[index]
# 创建图表函数
def create_figure(df, x_data, title, y_label, visible_traces=None):
    fig = go.Figure()

    if df is None or len(df) == 0:
        print(f"Warning: Empty dataframe for {title}")
        return fig
    for i in range(len(df)):
        # 检查是否为标准差行
        if title == 'Eff_Data':
            col1_value = str(df.iloc[i, 1])
            col2_value = str(df.iloc[i, 2])
            if '_STD' in col1_value or '_STD' in col2_value:
                continue
        name = f"{df.iloc[i, 0]}_{df.iloc[i, 1]}_{df.iloc[i, 2]}"
        name_1 = f"{df.iloc[i, 1]}"
        y_data = df.iloc[i, 3:].tolist()
        # 获取固定颜色
        color = get_color_for_name(name)
        fig.add_trace(go.Scatter(
            x=x_data,
            y=y_data,
            mode='lines',
            name=name_1,
            hovertemplate=f'config: {df.iloc[i, 0]}<br>sn: {df.iloc[i, 1]}<br>test case: {df.iloc[i, 2]}<br>band: %{{x}}<br>value: %{{y}}<extra></extra>',
            line=dict(width=1,color=color),
            visible=True if visible_traces is None or name in visible_traces else False
        ))
    fig.update_layout(
        title=title,
        showlegend=True,
        plot_bgcolor='white',  # 图表绘图区域背景颜色
        # paper_bgcolor='white',  # 整个图表画布背景色
        legend=dict(
            orientation="h",  # 水平排列
            yanchor="bottom",  # 锚定在底部
            y=1.02,  # 位置稍微高于图表顶部
            xanchor="right",  # 锚定在右侧
            x=1  # 右对齐
        ),
        margin=dict(l=30, r=30, t=30, b=30),
        hovermode='closest',
        xaxis=dict(title='Frequency (GHz)',
                   dtick=0.5,  # 刻度间隔
                   showgrid=True,  # 显示X轴网格线
                   gridwidth=1,  # 网格线宽度
                   gridcolor='darkgray',  # 网格线颜色
                   griddash='dash'  # 虚线样式
                   ),
        yaxis=dict(title=y_label,
                   showgrid=True,  # 显示Y轴网格线
                   gridwidth=1,  # 网格线宽度
                   gridcolor='darkgray',  # 网格线颜色
                   griddash='dash'  # 虚线样式
                   )
    )
    return fig


# 布局定义
app.layout = html.Div([
    html.H1("T11-ANT DOE Report", style={'textAlign': 'center'}),
    html.Div([
        # 控制区域（左侧）
        html.Div([
            # 数据系列选择
            html.Div([
                html.H3("Data series selection", style={'textAlign': 'center', 'marginBottom': '15px'}),
                dcc.Dropdown(
                    id='config-dropdown',
                    options=[{'label': config, 'value': config} for config in configs],
                    value=[configs[0]] if configs else [],  # 默认选择第一个配置
                    multi=True,
                    style={'marginBottom': '10px'}
                ),
                dcc.Dropdown(
                    id='serial-dropdown',
                    multi=True,
                    style={'marginBottom': '10px'}
                ),
                dcc.Dropdown(
                    id='testcase-dropdown',
                    multi=True,
                    style={'marginBottom': '10px'}
                )
            ], style={'marginBottom': '20px'}),

            # 坐标范围设置
            html.Div([
                html.H3("Coordinate range setting", style={'textAlign': 'center', 'marginBottom': '15px'}),
                html.Div([
                    html.Label("频率范围 (GHz):", style={'fontWeight': 'bold'}),
                    html.Div([
                        dcc.Input(id='x-min', type='number', placeholder='Min',
                                  style={'width': '45%', 'marginRight': '5%'}),
                        dcc.Input(id='x-max', type='number', placeholder='Max',
                                  style={'width': '45%'})
                    ], style={'display': 'flex', 'marginBottom': '10px'}),
                ]),
            ]),

            # Y轴范围设置
            html.Div([
                html.H3("Y-axis range setting", style={'textAlign': 'center', 'marginBottom': '15px'}),
                html.Div([
                    html.Label("S1p_Y-axis:", style={'fontWeight': 'bold'}),
                    html.Div([
                        dcc.Input(id='s1p-y-min', type='number', placeholder='Min',
                                  style={'width': '45%', 'marginRight': '5%'}),
                        dcc.Input(id='s1p-y-max', type='number', placeholder='Max',
                                  style={'width': '45%'})
                    ], style={'display': 'flex', 'marginBottom': '10px'}),
                    html.Div([
                        dcc.Input(id='s1p-y-dtick', type='number', placeholder='Tick Interval',
                                  style={'width': '100%'})
                    ], style={'marginBottom': '10px'})
                ], style={'display': 'flex', 'flexDirection': 'column'}),
                html.Div([
                    html.Label("Eff_Y-axis:", style={'fontWeight': 'bold'}),
                    html.Div([
                        dcc.Input(id='eff-y-min', type='number', placeholder='Min',
                                  style={'width': '45%', 'marginRight': '5%'}),
                        dcc.Input(id='eff-y-max', type='number', placeholder='Max',
                                  style={'width': '45%'})
                    ], style={'display': 'flex', 'marginBottom': '10px'}),
                    html.Div([
                        dcc.Input(id='eff-y-dtick', type='number', placeholder='Tick Interval',
                                  style={'width': '100%'})
                    ], style={'marginBottom': '10px'})
                ], style={'display': 'flex', 'flexDirection': 'column'}),
                html.Div([
                    html.Label("Std_Y-axis:", style={'fontWeight': 'bold'}),
                    html.Div([
                        dcc.Input(id='std-y-min', type='number', placeholder='Min',
                                  style={'width': '45%', 'marginRight': '5%'}),
                        dcc.Input(id='std-y-max', type='number', placeholder='Max',
                                  style={'width': '45%'})
                    ], style={'display': 'flex', 'marginBottom': '10px'}),
                    html.Div([
                        dcc.Input(id='std-y-dtick', type='number', placeholder='Tick Interval',
                                  style={'width': '100%'})
                    ], style={'marginBottom': '10px'})
                ], style={'display': 'flex', 'flexDirection': 'column'}),
                html.Div([
                    html.Label("Com_Y-axis:", style={'fontWeight': 'bold'}),
                    html.Div([
                        dcc.Input(id='comp-y-min', type='number', placeholder='Min',
                                  style={'width': '45%', 'marginRight': '5%'}),
                        dcc.Input(id='comp-y-max', type='number', placeholder='Max',
                                  style={'width': '45%'})
                    ], style={'display': 'flex', 'marginBottom': '10px'}),
                    html.Div([
                        dcc.Input(id='comp-y-dtick', type='number', placeholder='Tick Interval',
                                  style={'width': '100%'})
                    ], style={'marginBottom': '10px'})
                ], style={'display': 'flex', 'flexDirection': 'column'}),
            ], style={'marginBottom': '20px'}),

            # 背景范围设置
            html.Div([
                html.H3("Background scope 1 setting", style={'textAlign': 'center', 'marginBottom': '15px'}),
                html.Div([
                    html.Label("frequency range (GHz):", style={'fontWeight': 'bold'}),
                    html.Div([
                        dcc.Input(id='bg-min', type='number', placeholder='Min',

                                  style={'width': '45%', 'marginRight': '5%'}),
                        dcc.Input(id='bg-max', type='number', placeholder='Max', style={'width': '45%'})
                    ], style={'display': 'flex', 'marginBottom': '10px'}),
                ]),
            ], style={'marginBottom': '20px'}),

            # 第二个背景范围设置
            html.Div([
                html.H3("Background scope 2 setting", style={'textAlign': 'center', 'marginBottom': '15px'}),
                html.Div([
                    html.Label("frequency range (GHz):", style={'fontWeight': 'bold'}),
                    html.Div([
                        dcc.Input(id='bg2-min', type='number', placeholder='Min',
                                  style={'width': '45%', 'marginRight': '5%'}),
                        dcc.Input(id='bg2-max', type='number', placeholder='Max', style={'width': '45%'})
                    ], style={'display': 'flex', 'marginBottom': '10px'}),
                ]),
            ], style={'marginBottom': '20px'}),

            # 第三个背景范围设置
            html.Div([
                html.H3("Background scope 3 setting", style={'textAlign': 'center', 'marginBottom': '15px'}),
                html.Div([
                    html.Label("frequency range (GHz):", style={'fontWeight': 'bold'}),
                    html.Div([
                        dcc.Input(id='bg3-min', type='number', placeholder='Min',
                                  style={'width': '45%', 'marginRight': '5%'}),
                        dcc.Input(id='bg3-max', type='number', placeholder='Max', style={'width': '45%'})
                    ], style={'display': 'flex', 'marginBottom': '10px'}),
                ]),
            ], style={'marginBottom': '20px'}),

            # 数据统计信息
            html.Div([
                html.P(f"总共 {len(configs)} 个配置")
            ], style={'marginTop': '20px', 'fontSize': '13px', 'color': '#666', 'textAlign': 'center'})
        ], style={
            'width': '20%',
            'float': 'left',
            'padding': '15px',
            'border': '1px solid #ddd',
            'borderRadius': '5px',
            'backgroundColor': '#f9f9f9',
            'boxSizing': 'border-box'
        }),

        # 图表区域（右侧）
        html.Div([
            # 第一行图表
            html.Div([
                html.Div([
                    dcc.Graph(id='s1p-graph', style={'height': '500px'},
                    #清晰度调整
                    # config={
                    #                 'modeBarButtonsToAdd': ['toImage'],
                    #                 'toImageButtonOptions': {
                    #                     'format': 'png',  # 输出格式: png, svg, jpeg, webp
                    #                     'filename': 'S1P_Data_Chart',  # 文件名
                    #                     'height': 400,   # 图像高度
                    #                     'width': 600,    # 图像宽度
                    #                     'scale': 4        # 缩放倍数，提高清晰度
                    #                 }
                    #             }
                              )
                ], style={'width': '50%', 'display': 'inline-block'}),
                html.Div([
                    dcc.Graph(id='eff-graph', style={'height': '500px'})
                ], style={'width': '50%', 'display': 'inline-block'})
            ], style={'width': '100%', 'display': 'flex'}),

            # 第二行图表
            html.Div([
                html.Div([
                    dcc.Graph(id='eff-std-graph', style={'height': '500px'})
                ], style={'width': '50%', 'display': 'inline-block'}),
                html.Div([
                    dcc.Graph(id='new-graph', style={'height': '500px'})
                ], style={'width': '50%', 'display': 'inline-block'})
            ], style={'width': '100%', 'display': 'flex'})
        ], style={'width': '78%', 'float': 'right'}),
    ], style={'width': '100%', 'overflow': 'hidden'}),
])


# 回调函数：更新Serial Number下拉菜单
@app.callback(
    [Output('serial-dropdown', 'options'),
     Output('serial-dropdown', 'value')],
    [Input('config-dropdown', 'value')]
)
def update_serial_dropdown(selected_configs):
    if not selected_configs:
        return [], []

    try:
        all_serials = set()
        for config in selected_configs:
            if config in data_dict:
                all_serials.update(data_dict[config].keys())

        serials = sorted(list(all_serials))
        options = [{'label': serial, 'value': serial} for serial in serials]
        # 返回所有选项和第一个值作为默认值
        return options, [serials[0]] if serials else []
    except Exception as e:
        print(f"Error in update_serial_dropdown: {e}")
        return [], []


# 回调函数：更新Test case下拉菜单
@app.callback(
    [Output('testcase-dropdown', 'options'),
     Output('testcase-dropdown', 'value')],
    [Input('config-dropdown', 'value'),
     Input('serial-dropdown', 'value')]
)
def update_testcase_dropdown(selected_configs, selected_serials):
    if not selected_configs or not selected_serials:
        return [], []

    try:
        all_test_cases = set()
        for config in selected_configs:
            if config in data_dict:
                for serial in selected_serials:
                    if serial in data_dict[config]:
                        all_test_cases.update(data_dict[config][serial])

        test_cases = sorted(list(all_test_cases))
        options = [{'label': case, 'value': case} for case in test_cases]
        # 返回所有选项和第一个值作为默认值
        return options, [test_cases[0]] if test_cases else []
    except Exception as e:
        print(f"Error in update_testcase_dropdown: {e}")
        return [], []


# 回调函数：更新图表
@app.callback(
    [Output('s1p-graph', 'figure'),
     Output('eff-graph', 'figure'),
     Output('eff-std-graph', 'figure'),
     Output('new-graph', 'figure')],
    [Input('config-dropdown', 'value'),
     Input('serial-dropdown', 'value'),
     Input('testcase-dropdown', 'value'),
     Input('x-min', 'value'),
     Input('x-max', 'value'),
     Input('bg-min', 'value'),
     Input('bg-max', 'value'),
     Input('bg2-min', 'value'),
     Input('bg2-max', 'value'),
     Input('bg3-min', 'value'),
     Input('bg3-max', 'value'),
     Input('eff-y-min', 'value'),
     Input('eff-y-max', 'value'),
     Input('s1p-y-min', 'value'),
     Input('s1p-y-max', 'value'),
     Input('std-y-min', 'value'),
     Input('std-y-max', 'value'),
     Input('comp-y-min', 'value'),
     Input('comp-y-max', 'value'),
     Input('s1p-y-dtick', 'value'),
     Input('eff-y-dtick', 'value'),
     Input('std-y-dtick', 'value'),
     Input('comp-y-dtick', 'value')
    ],
    prevent_initial_call=True  # 改为True
)
def update_graphs(selected_configs, selected_serials, selected_testcases, x_min, x_max,
                  bg_min, bg_max, bg2_min, bg2_max, bg3_min, bg3_max,
                  eff_y_min, eff_y_max, s1p_y_min, s1p_y_max,
                  std_y_min, std_y_max, comp_y_min, comp_y_max,
                  s1p_y_dtick, eff_y_dtick, std_y_dtick, comp_y_dtick):
    try:
        # 验证输入值的有效性
        def validate_numeric_input(value):
            if value is None:
                return None
            try:
                float(value)
                return float(value)
            except (ValueError, TypeError):
                return None

        # 验证所有输入值
        x_min = validate_numeric_input(x_min)
        x_max = validate_numeric_input(x_max)
        bg_min = validate_numeric_input(bg_min)
        bg_max = validate_numeric_input(bg_max)
        bg2_min = validate_numeric_input(bg2_min)
        bg2_max = validate_numeric_input(bg2_max)
        bg3_min = validate_numeric_input(bg3_min)
        bg3_max = validate_numeric_input(bg3_max)
        eff_y_min = validate_numeric_input(eff_y_min)
        eff_y_max = validate_numeric_input(eff_y_max)
        s1p_y_min = validate_numeric_input(s1p_y_min)
        s1p_y_max = validate_numeric_input(s1p_y_max)
        std_y_min = validate_numeric_input(std_y_min)
        std_y_max = validate_numeric_input(std_y_max)
        comp_y_min = validate_numeric_input(comp_y_min)
        comp_y_max = validate_numeric_input(comp_y_max)
        s1p_y_dtick = validate_numeric_input(s1p_y_dtick)
        eff_y_dtick = validate_numeric_input(eff_y_dtick)
        std_y_dtick = validate_numeric_input(std_y_dtick)
        comp_y_dtick = validate_numeric_input(comp_y_dtick)

        # 创建mask
        mask = (
                (df_eff['Config'].isin(selected_configs)) &
                (df_eff['Serial Number'].isin(selected_serials)) &
                (df_eff['Test Case'].isin(selected_testcases))
        )

        # 获取匹配的数据行
        matched_rows = df_eff[mask]
        selected_names = [f"{row['Config']}_{row['Serial Number']}_{row['Test Case']}" for _, row in
                          matched_rows.iterrows()]

        # 创建图表
        s1p_fig = create_figure(df_s1p, X_s1p, 'S1P_Data', 'Magnitude(dB)', selected_names)
        eff_fig = create_figure(df_eff, X_eff, 'Eff_Data', 'Magnitude(dB)', selected_names)

        # 处理标准差数据
        std_rows = df_std[df_std['Serial Number'].str.contains('_STD', na=False)]
        df_eff_fig = create_figure(std_rows, X_eff, 'Eff_Std', 'Standard Deviation', selected_names)

        # 处理补偿值数据
        new_fig = create_figure(df_comp, X_com, 'Eff/S1P_Com', 'Compensation Value', selected_names)

        # 为所有图表添加背景框和范围控制
        for fig in [s1p_fig, eff_fig, df_eff_fig, new_fig]:
            # 计算背景范围值（始终执行）
            bg_min_val = bg_min if bg_min is not None else (x_min if x_min is not None else min(X_s1p))
            bg_max_val = bg_max if bg_max is not None else (x_max if x_max is not None else max(X_s1p))

            # 更新x轴范围（添加验证）
            if x_min is not None and x_max is not None:
                if x_min < x_max:  # 确保最小值小于最大值
                    fig.update_xaxes(range=[x_min, x_max])
            elif x_min is not None:
                # 只有最小值时的处理
                fig.update_xaxes(range=[x_min, max(X_s1p)])
            elif x_max is not None:
                # 只有最大值时的处理
                fig.update_xaxes(range=[min(X_s1p), x_max])

            # 条件性添加第一个背景框
            if bg_min is not None and bg_max is not None:
                fig.add_vrect(
                    x0=max(min(X_s1p), bg_min_val),
                    x1=min(max(X_s1p), bg_max_val),
                    fillcolor="darkred",
                    opacity=0.2,
                    layer="below",
                    line_width=0
                )

            # 第二个背景框
            if bg2_min is not None and bg2_max is not None:
                fig.add_vrect(
                    x0=max(min(X_s1p), bg2_min),
                    x1=min(max(X_s1p), bg2_max),
                    fillcolor="darkblue",
                    opacity=0.2,
                    layer="below",
                    line_width=0
                )

            # 第三个背景框
            if bg3_min is not None and bg3_max is not None:
                fig.add_vrect(
                    x0=max(min(X_s1p), bg3_min),
                    x1=min(max(X_s1p), bg3_max),
                    fillcolor="darkgreen",
                    opacity=0.2,
                    layer="below",
                    line_width=0
                )

        # 应用Y轴范围和刻度间隔
        if eff_y_min is not None and eff_y_max is not None:
            if eff_y_min < eff_y_max:
                eff_fig.update_yaxes(range=[eff_y_min, eff_y_max])
                if eff_y_dtick is not None and eff_y_dtick > 0:
                    eff_fig.update_yaxes(dtick=eff_y_dtick)
        elif eff_y_min is not None:
            eff_fig.update_yaxes(range=[eff_y_min, max(df_eff.iloc[:, 3:].max().max(), eff_y_min + 1)])
            if eff_y_dtick is not None and eff_y_dtick > 0:
                eff_fig.update_yaxes(dtick=eff_y_dtick)
        elif eff_y_max is not None:
            eff_fig.update_yaxes(range=[min(df_eff.iloc[:, 3:].min().min(), eff_y_max - 1), eff_y_max])
            if eff_y_dtick is not None and eff_y_dtick > 0:
                eff_fig.update_yaxes(dtick=eff_y_dtick)

        if s1p_y_min is not None and s1p_y_max is not None:
            if s1p_y_min < s1p_y_max:
                s1p_fig.update_yaxes(range=[s1p_y_min, s1p_y_max])
                if s1p_y_dtick is not None and s1p_y_dtick > 0:
                    s1p_fig.update_yaxes(dtick=s1p_y_dtick)
        elif s1p_y_min is not None:
            s1p_fig.update_yaxes(range=[s1p_y_min, max(df_s1p.iloc[:, 3:].max().max(), s1p_y_min + 1)])
            if s1p_y_dtick is not None and s1p_y_dtick > 0:
                s1p_fig.update_yaxes(dtick=s1p_y_dtick)
        elif s1p_y_max is not None:
            s1p_fig.update_yaxes(range=[min(df_s1p.iloc[:, 3:].min().min(), s1p_y_max - 1), s1p_y_max])
            if s1p_y_dtick is not None and s1p_y_dtick > 0:
                s1p_fig.update_yaxes(dtick=s1p_y_dtick)

        if std_y_min is not None and std_y_max is not None:
            if std_y_min < std_y_max:
                df_eff_fig.update_yaxes(range=[std_y_min, std_y_max])
                if std_y_dtick is not None and std_y_dtick > 0:
                    df_eff_fig.update_yaxes(dtick=std_y_dtick)
        elif std_y_min is not None:
            df_eff_fig.update_yaxes(range=[std_y_min, max(df_std.iloc[:, 3:].max().max(), std_y_min + 1)])
            if std_y_dtick is not None and std_y_dtick > 0:
                df_eff_fig.update_yaxes(dtick=std_y_dtick)
        elif std_y_max is not None:
            df_eff_fig.update_yaxes(range=[min(df_std.iloc[:, 3:].min().min(), std_y_max - 1), std_y_max])
            if std_y_dtick is not None and std_y_dtick > 0:
                df_eff_fig.update_yaxes(dtick=std_y_dtick)

        if comp_y_min is not None and comp_y_max is not None:
            if comp_y_min < comp_y_max:
                new_fig.update_yaxes(range=[comp_y_min, comp_y_max])
                if comp_y_dtick is not None and comp_y_dtick > 0:
                    new_fig.update_yaxes(dtick=comp_y_dtick)
        elif comp_y_min is not None:
            new_fig.update_yaxes(range=[comp_y_min, max(df_comp.iloc[:, 3:].max().max(), comp_y_min + 1)])
            if comp_y_dtick is not None and comp_y_dtick > 0:
                new_fig.update_yaxes(dtick=comp_y_dtick)
        elif comp_y_max is not None:
            new_fig.update_yaxes(range=[min(df_comp.iloc[:, 3:].min().min(), comp_y_max - 1), comp_y_max])
            if comp_y_dtick is not None and comp_y_dtick > 0:
                new_fig.update_yaxes(dtick=comp_y_dtick)

        return s1p_fig, eff_fig, df_eff_fig, new_fig

    except Exception as e:
        print(f"Error in update_graphs: {e}")
        # 返回空图表
        empty_fig = go.Figure()
        return empty_fig, empty_fig, empty_fig, empty_fig


if __name__ == '__main__':
    app.run(debug=False, port=8050)
