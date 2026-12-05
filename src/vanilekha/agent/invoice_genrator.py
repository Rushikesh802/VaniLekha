from .state import ChatState


def pdf_genration(state: ChatState):
    farmer_data = state['farmer_work_data']
    print('pdf successfullyy genrated!')
    print(f'\n {farmer_data}')